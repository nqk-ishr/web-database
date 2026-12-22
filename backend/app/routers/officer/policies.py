"""Cổng nhân viên bảo hiểm: danh sách hợp đồng (tìm kiếm, lọc trạng thái, phân trang)."""
from typing import Optional

from fastapi import APIRouter, Depends, Query

from app.core.config import ADMIN, INSURANCE, TODAY
from app.core.pagination import PageParams, like, paginate
from app.core.security import need
from app.db.session import tx
from app.schemas.filters import PolicyStatusF, Sort, direction

router = APIRouter()

POLICY_SELECT = f"""
    po.policy_id, po.certificate_code, ve.plate_number, pr.name AS product_name,
    i.name AS insurer, bu.full_name AS buyer_name, po.start_date, po.end_date,
    po.premium, po.status, po.created_at,
    (po.status = 'active' AND po.end_date < {TODAY}) AS is_expired"""
POLICY_FROM = """
    FROM insurance_policies po
    JOIN insurance_products pr ON pr.product_id = po.product_id
    JOIN insurers i            ON i.insurer_id = pr.insurer_id
    JOIN vehicles ve           ON ve.vehicle_id = po.vehicle_id
    JOIN users bu              ON bu.user_id = po.buyer_id"""

# "Hết hạn" không lưu trong CSDL: suy ra từ end_date, nên "active" và "expired" tách nhau theo ngày
STATUS_SQL = {
    "pending_payment": "po.status = 'pending_payment'",
    "active": f"po.status = 'active' AND po.end_date >= {TODAY}",
    "expired": f"po.status = 'active' AND po.end_date < {TODAY}",
    "cancelled": "po.status = 'cancelled'",
}


@router.get("/policies")
def policy_list(status: PolicyStatusF = "all",
                search: Optional[str] = Query(None, alias="q", max_length=100,
                                              description="Biển số, mã giấy chứng nhận, tên người mua"),
                sort: Sort = "newest",
                pg: PageParams = Depends(), u=Depends(need(INSURANCE, ADMIN))):
    """Nhân viên bảo hiểm chỉ thấy hợp đồng thuộc công ty mình; quản trị thấy tất cả."""
    where, args = [], {}
    if u["role"] == INSURANCE:
        where.append("pr.insurer_id = %(ins)s")        # insurer_id NULL => không khớp dòng nào (an toàn)
        args["ins"] = u["insurer_id"]
    if status != "all":
        where.append(STATUS_SQL[status])
    if search:
        where.append("(ve.plate_number ILIKE %(s)s OR po.certificate_code ILIKE %(s)s OR bu.full_name ILIKE %(s)s)")
        args["s"] = like(search)
    d = direction(sort)
    with tx() as cur:
        return paginate(cur, POLICY_SELECT, POLICY_FROM, where, args, f"po.created_at {d}, po.policy_id {d}", pg)
