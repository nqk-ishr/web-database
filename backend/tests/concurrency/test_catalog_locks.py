"""Đồng thời: tạo trùng danh mục cùng lúc, và sửa gói bảo hiểm trong lúc có người mua."""
import datetime as dt
import os
import uuid
from concurrent.futures import ThreadPoolExecutor, TimeoutError

import psycopg
import pytest
from fastapi.testclient import TestClient

from app.main import app

pytestmark = [pytest.mark.integration, pytest.mark.concurrency]


@pytest.fixture(scope="module")
def admin(login):
    return login("admin01")


def _tag():
    return uuid.uuid4().hex[:10].upper()


def _created(client, admin, res, body):
    r = client.post(f"/api/admin/{res}", json=body, headers=admin)
    assert r.status_code == 201, r.text
    return r.json()


def _new_product(client, admin):
    insurer = _created(client, admin, "insurers", {"code": f"INS_{_tag()}", "name": f"Công ty thử {_tag()}"})
    vtype = _created(client, admin, "vehicle-types", {"name": f"zz Loại {_tag()}", "usage_purpose": "Cá nhân"})
    body = {"insurer_id": insurer["insurer_id"], "vehicle_type_id": vtype["vehicle_type_id"],
            "name": f"Gói {_tag()}", "premium": 100_000, "term_months": 12, "liability_limit": 50_000_000}
    return _created(client, admin, "insurance-products", body)


@pytest.mark.parametrize("res", ["cameras", "insurers", "violation-types", "vehicle-types", "insurance-products"])
def test_parallel_duplicate_create_only_one_wins(client, admin, res):
    tag = _tag()
    if res == "insurance-products":
        base = _new_product(client, admin)
        body = {k: base[k] for k in ("insurer_id", "vehicle_type_id")}
        body.update(name=f"Gói {tag}", premium=1000, term_months=12, liability_limit=1000)
    else:
        body = {"cameras": {"code": f"C_{tag}", "location_name": "x"},
                "insurers": {"code": f"I_{tag}", "name": "x"},
                "violation-types": {"code": f"V_{tag}", "description": "x", "min_fine": 1, "max_fine": 2},
                "vehicle-types": {"name": f"zz {tag}", "usage_purpose": "Cá nhân"}}[res]

    def run(_):
        with TestClient(app) as c:
            return c.post(f"/api/admin/{res}", json=body, headers=admin).status_code

    with ThreadPoolExecutor(max_workers=5) as ex:
        codes = sorted(ex.map(run, range(5)))
    assert codes == [201, 409, 409, 409, 409]


def _call_while_locked(conn, call):
    """Gọi API khi `conn` đang giữ khóa: phải chờ, chỉ trả lời sau khi `conn` commit."""
    with ThreadPoolExecutor(max_workers=1) as ex:
        future = ex.submit(call)
        try:
            with pytest.raises(TimeoutError):
                future.result(timeout=1.5)
        finally:
            conn.commit()
        return future.result(timeout=10)


def test_update_waits_for_purchase_in_progress(client, admin, owner, make_vehicle, user_id):
    product, other = _new_product(client, admin), _new_product(client, admin)
    vehicle = make_vehicle(owner, type_id=product["vehicle_type_id"])
    buyer = user_id(owner)
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        # mô phỏng buy_policy đang chạy dở: giữ FOR SHARE trên gói, đã INSERT nhưng chưa commit
        conn.execute("SELECT 1 FROM insurance_products WHERE product_id = %s FOR SHARE", (product["product_id"],))
        conn.execute("""INSERT INTO insurance_policies (vehicle_id, product_id, buyer_id, start_date)
                        VALUES (%s, %s, %s, %s)""",
                     (vehicle["vehicle_id"], product["product_id"], buyer, dt.date.today()))
        r = _call_while_locked(conn, lambda: client.patch(
            f"/api/admin/insurance-products/{product['product_id']}",
            json={"insurer_id": other["insurer_id"]}, headers=admin))
    assert r.status_code == 409, r.text


def test_purchase_waits_for_deactivation_in_progress(client, admin, owner, make_vehicle, buy_policy):
    product = _new_product(client, admin)
    vehicle = make_vehicle(owner, type_id=product["vehicle_type_id"])
    with psycopg.connect(os.environ["DATABASE_URL"]) as conn:
        # mô phỏng quản trị đang ngừng bán gói: FOR UPDATE rồi UPDATE, chưa commit
        conn.execute("SELECT 1 FROM insurance_products WHERE product_id = %s FOR UPDATE", (product["product_id"],))
        conn.execute("UPDATE insurance_products SET is_active = false WHERE product_id = %s", (product["product_id"],))
        r = _call_while_locked(conn, lambda: buy_policy(owner, vehicle, product))
    assert r.status_code == 400, r.text
