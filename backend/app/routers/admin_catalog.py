"""Quản trị danh mục: loại xe, loại lỗi và khung phạt, camera, công ty và gói bảo hiểm. Chỉ vai trò admin.

Ghi chú thiết kế:
  * Không có endpoint xóa. Loại lỗi, công ty, gói bảo hiểm ngừng dùng bằng is_active = false.
  * "Trùng mã" (không phân biệt hoa thường): loại lỗi, camera, công ty theo `code`; loại xe theo
    (name, usage_purpose); gói theo (insurer_id, vehicle_type_id, name).
  * Gói đã có hợp đồng (mọi trạng thái) không đổi được công ty hoặc loại xe.
  * GET /admin/insurers nằm ở routers/admin.py.
"""
from contextlib import contextmanager

import psycopg
from fastapi import APIRouter, Depends, HTTPException
from psycopg import errors as pgerr

from app.core.config import ADMIN
from app.core.security import need
from app.db.session import found, q, q1, tx
from app.schemas.catalog import (NewCamera, NewInsurer, NewProduct, NewVehicleType, NewViolationType,
                                 UpdateCamera, UpdateInsurer, UpdateProduct, UpdateVehicleType,
                                 UpdateViolationType)
from app.services.audit import log_audit

router = APIRouter(prefix="/admin", tags=["admin"])

# Mã được nghiệp vụ tham chiếu trực tiếp (services/violation.py) nên không cho đổi
RESERVED_CODES = {"NO_COMPULSORY_INSURANCE"}


@contextmanager
def catalog_tx():
    """Như tx() nhưng tự dịch lỗi ràng buộc/kiểu dữ liệu, không để thông báo của CSDL lọt ra ngoài."""
    with tx() as cur:
        try:
            yield cur
        except pgerr.UniqueViolation:
            raise HTTPException(409, "Mã hoặc tên đã tồn tại")
        except pgerr.ForeignKeyViolation:
            raise HTTPException(400, "Tham chiếu đến dữ liệu không tồn tại")
        except (pgerr.CheckViolation, pgerr.NotNullViolation, psycopg.DataError):
            raise HTTPException(422, "Dữ liệu không hợp lệ")


# table, pk, cột khóa... đều là hằng số trong code; dữ liệu người dùng chỉ đi qua tham số
def _ensure_unique(cur, table, pk, key: dict, own_id=None, msg="Mã đã tồn tại"):
    """Khóa theo bảng rồi mới kiểm tra, nên hai yêu cầu cùng lúc không cùng lọt qua."""
    cur.execute("SELECT pg_advisory_xact_lock(hashtext(%s))", (table,))
    cond = [f"lower({c}) IS NOT DISTINCT FROM lower(%({c})s::text)" if v is None or isinstance(v, str)
            else f"{c} = %({c})s" for c, v in key.items()]
    if own_id is not None:
        cond.append(f"{pk} <> %(_own)s")
    if q1(cur, f"SELECT 1 FROM {table} WHERE {' AND '.join(cond)}", {**key, "_own": own_id}):
        raise HTTPException(409, msg)


def _changes(b, nullable=()) -> dict:
    changes = b.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(400, "Không có trường nào để cập nhật")
    empty = [c for c, v in changes.items() if v is None and c not in nullable]
    if empty:
        raise HTTPException(400, f"Không được để trống: {', '.join(empty)}")
    return changes


def _lock(cur, table, pk, rid, msg):
    return found(q1(cur, f"SELECT * FROM {table} WHERE {pk} = %s FOR UPDATE", (rid,)), msg)


def _insert(cur, actor, table, pk, entity, data: dict):
    cols = list(data)                                   # tên cột lấy từ model, không phải từ người dùng
    row = q1(cur, f"INSERT INTO {table} ({', '.join(cols)}) VALUES ({', '.join('%(' + c + ')s' for c in cols)}) "
                  f"RETURNING *", data)
    log_audit(cur, actor["user_id"], f"{entity}.create", entity, row[pk], data)
    return row


def _update(cur, actor, table, pk, entity, rid, changes: dict):
    cols = list(changes)                                # tên cột lấy từ model, không phải từ người dùng
    row = q1(cur, f"UPDATE {table} SET {', '.join(c + ' = %(' + c + ')s' for c in cols)} "
                  f"WHERE {pk} = %(_id)s RETURNING *", {**changes, "_id": rid})
    log_audit(cur, actor["user_id"], f"{entity}.update", entity, rid, {"fields": cols, "new": changes})
    return row


# ----- loại xe -------------------------------------------------------
@router.get("/vehicle-types")
def list_vehicle_types(u=Depends(need(ADMIN))):
    with catalog_tx() as cur:
        return q(cur, "SELECT * FROM vehicle_types ORDER BY vehicle_type_id")


@router.post("/vehicle-types", status_code=201)
def create_vehicle_type(b: NewVehicleType, u=Depends(need(ADMIN))):
    with catalog_tx() as cur:
        _ensure_unique(cur, "vehicle_types", "vehicle_type_id",
                       {"name": b.name, "usage_purpose": b.usage_purpose}, msg="Loại xe đã tồn tại")
        return _insert(cur, u, "vehicle_types", "vehicle_type_id", "vehicle_type", b.model_dump())


@router.patch("/vehicle-types/{tid}")
def update_vehicle_type(tid: int, b: UpdateVehicleType, u=Depends(need(ADMIN))):
    changes = _changes(b)
    with catalog_tx() as cur:
        new = {**_lock(cur, "vehicle_types", "vehicle_type_id", tid, "Không tìm thấy loại xe"), **changes}
        _ensure_unique(cur, "vehicle_types", "vehicle_type_id",
                       {"name": new["name"], "usage_purpose": new["usage_purpose"]}, tid, "Loại xe đã tồn tại")
        return _update(cur, u, "vehicle_types", "vehicle_type_id", "vehicle_type", tid, changes)


# ----- loại lỗi và khung phạt ----------------------------------------
def _check_fines(min_fine, max_fine):
    if min_fine > max_fine:
        raise HTTPException(422, "Mức phạt tối thiểu không được lớn hơn mức tối đa")


@router.get("/violation-types")
def list_violation_types(u=Depends(need(ADMIN))):
    """Gồm cả loại đã ngừng dùng (danh mục cho form chỉ trả loại đang dùng)."""
    with catalog_tx() as cur:
        return q(cur, "SELECT * FROM violation_types ORDER BY violation_type_id")


@router.post("/violation-types", status_code=201)
def create_violation_type(b: NewViolationType, u=Depends(need(ADMIN))):
    _check_fines(b.min_fine, b.max_fine)
    with catalog_tx() as cur:
        _ensure_unique(cur, "violation_types", "violation_type_id", {"code": b.code})
        return _insert(cur, u, "violation_types", "violation_type_id", "violation_type", b.model_dump())


@router.patch("/violation-types/{tid}")
def update_violation_type(tid: int, b: UpdateViolationType, u=Depends(need(ADMIN))):
    """Đổi khung phạt không làm đổi mức phạt đã ghi trên các quyết định đã ra.

    Nhưng trigger của vi phạm so mức phạt với khung HIỆN TẠI mỗi lần đổi trạng thái (ví dụ khi nộp phạt), nên không
    được thu hẹp khung nếu còn vi phạm đã thông báo có mức phạt nằm ngoài khung mới: chủ xe sẽ không nộp phạt được.
    """
    changes = _changes(b)
    with catalog_tx() as cur:
        old = _lock(cur, "violation_types", "violation_type_id", tid, "Không tìm thấy loại lỗi")
        new = {**old, **changes}
        _check_fines(new["min_fine"], new["max_fine"])
        if {"min_fine", "max_fine"} & changes.keys():
            out = q1(cur, "SELECT count(*) AS n FROM violations WHERE violation_type_id = %(t)s AND status = 'notified' "
                          "AND (fine_amount < %(mn)s OR fine_amount > %(mx)s)",
                     {"t": tid, "mn": new["min_fine"], "mx": new["max_fine"]})
            if out["n"]:
                raise HTTPException(409, f"Có {out['n']} vi phạm đã thông báo có mức phạt ngoài khung mới, không thu hẹp được")
        if old["code"] in RESERVED_CODES and new["code"] != old["code"]:
            raise HTTPException(409, "Mã này được hệ thống sử dụng, không đổi được")
        if "code" in changes:
            _ensure_unique(cur, "violation_types", "violation_type_id", {"code": new["code"]}, tid)
        return _update(cur, u, "violation_types", "violation_type_id", "violation_type", tid, changes)


# ----- camera --------------------------------------------------------
@router.get("/cameras")
def list_cameras(u=Depends(need(ADMIN))):
    with catalog_tx() as cur:
        return q(cur, "SELECT * FROM cameras ORDER BY camera_id")


@router.post("/cameras", status_code=201)
def create_camera(b: NewCamera, u=Depends(need(ADMIN))):
    with catalog_tx() as cur:
        _ensure_unique(cur, "cameras", "camera_id", {"code": b.code})
        return _insert(cur, u, "cameras", "camera_id", "camera", b.model_dump())


@router.patch("/cameras/{cid}")
def update_camera(cid: int, b: UpdateCamera, u=Depends(need(ADMIN))):
    changes = _changes(b)
    with catalog_tx() as cur:
        _lock(cur, "cameras", "camera_id", cid, "Không tìm thấy camera")
        if "code" in changes:
            _ensure_unique(cur, "cameras", "camera_id", {"code": changes["code"]}, cid)
        return _update(cur, u, "cameras", "camera_id", "camera", cid, changes)


# ----- công ty bảo hiểm ----------------------------------------------
@router.post("/insurers", status_code=201)
def create_insurer(b: NewInsurer, u=Depends(need(ADMIN))):
    with catalog_tx() as cur:
        _ensure_unique(cur, "insurers", "insurer_id", {"code": b.code})
        return _insert(cur, u, "insurers", "insurer_id", "insurer", b.model_dump())


@router.patch("/insurers/{iid}")
def update_insurer(iid: int, b: UpdateInsurer, u=Depends(need(ADMIN))):
    changes = _changes(b)
    with catalog_tx() as cur:
        _lock(cur, "insurers", "insurer_id", iid, "Không tìm thấy công ty bảo hiểm")
        if "code" in changes:
            _ensure_unique(cur, "insurers", "insurer_id", {"code": changes["code"]}, iid)
        return _update(cur, u, "insurers", "insurer_id", "insurer", iid, changes)


# ----- gói bảo hiểm --------------------------------------------------
def _check_insurer_active(cur, insurer_id):
    if not q1(cur, "SELECT 1 FROM insurers WHERE insurer_id = %s AND is_active", (insurer_id,)):
        raise HTTPException(400, "Công ty bảo hiểm không tồn tại hoặc đã ngừng hoạt động")


def _product_key(row):
    return {c: row[c] for c in ("insurer_id", "vehicle_type_id", "name")}


@router.get("/insurance-products")
def list_products(u=Depends(need(ADMIN))):
    with catalog_tx() as cur:
        return q(cur, """SELECT p.*, i.name AS insurer, vt.name AS vehicle_type, vt.usage_purpose,
                                EXISTS (SELECT 1 FROM insurance_policies po
                                        WHERE po.product_id = p.product_id) AS has_policies
                         FROM insurance_products p
                         JOIN insurers i USING (insurer_id)
                         JOIN vehicle_types vt USING (vehicle_type_id)
                         ORDER BY p.product_id""")


@router.post("/insurance-products", status_code=201)
def create_product(b: NewProduct, u=Depends(need(ADMIN))):
    with catalog_tx() as cur:
        _check_insurer_active(cur, b.insurer_id)
        _ensure_unique(cur, "insurance_products", "product_id", _product_key(b.model_dump()),
                       msg="Công ty đã có gói cùng tên cho loại xe này")
        return _insert(cur, u, "insurance_products", "product_id", "insurance_product", b.model_dump())


@router.patch("/insurance-products/{pid}")
def update_product(pid: int, b: UpdateProduct, u=Depends(need(ADMIN))):
    """Đổi giá/hạn mức chỉ áp dụng cho hợp đồng mua sau đó."""
    changes = _changes(b)
    with catalog_tx() as cur:
        # FOR UPDATE: chờ các giao dịch mua gói đang dở (buy_policy giữ FOR SHARE) rồi mới đếm hợp đồng
        old = _lock(cur, "insurance_products", "product_id", pid, "Không tìm thấy gói bảo hiểm")
        new = {**old, **changes}
        moved = [c for c in ("insurer_id", "vehicle_type_id") if new[c] != old[c]]
        if moved and q1(cur, "SELECT 1 FROM insurance_policies WHERE product_id = %s LIMIT 1", (pid,)):
            raise HTTPException(409, "Gói đã có hợp đồng, không đổi được công ty hoặc loại xe")
        if "insurer_id" in moved:
            _check_insurer_active(cur, new["insurer_id"])
        if moved or "name" in changes:
            _ensure_unique(cur, "insurance_products", "product_id", _product_key(new), pid,
                           "Công ty đã có gói cùng tên cho loại xe này")
        return _update(cur, u, "insurance_products", "product_id", "insurance_product", pid, changes)
