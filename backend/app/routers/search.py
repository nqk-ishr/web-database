"""Tìm kiếm chung trên thanh đầu trang. Mỗi vai trò chỉ tìm trong dữ liệu được phép xem."""
from fastapi import APIRouter, Depends, Query

from app.core.config import ADMIN, INSURANCE, OWNER, REGISTRAR, VIOLATION
from app.core.pagination import like
from app.core.security import current_user
from app.db.session import q, tx

router = APIRouter()

VEH = ("vehicle", "SELECT v.vehicle_id AS id, v.plate_number AS title, vt.name AS subtitle FROM vehicles v JOIN vehicle_types vt USING (vehicle_type_id)")
VIO = ("violation", "SELECT v.violation_id AS id, v.plate_number_captured AS title, t.description AS subtitle FROM violations v JOIN violation_types t USING (violation_type_id)")
REQ = ("request", "SELECT r.request_id AS id, 'Hồ sơ #' || r.request_id AS title, COALESCE(v.plate_number, r.declared_chassis_number) AS subtitle FROM registration_requests r LEFT JOIN vehicles v USING (vehicle_id)")
POL = ("policy", "SELECT po.policy_id AS id, po.certificate_code AS title, v.plate_number AS subtitle FROM insurance_policies po JOIN vehicles v USING (vehicle_id) JOIN insurance_products pr USING (product_id)")
CLM = ("claim", "SELECT c.claim_id AS id, 'Yêu cầu #' || c.claim_id AS title, v.plate_number AS subtitle FROM insurance_claims c JOIN insurance_policies po USING (policy_id) JOIN vehicles v USING (vehicle_id) JOIN insurance_products pr USING (product_id)")
USR = ("user", "SELECT u.user_id AS id, u.username AS title, u.full_name AS subtitle FROM users u")

# vai trò -> [(nguồn, cột được tìm, điều kiện phạm vi)]
SCOPES = {
    OWNER: [
        (VEH, ["v.plate_number"], "EXISTS (SELECT 1 FROM ownership_history o WHERE o.vehicle_id = v.vehicle_id AND o.owner_id = %(uid)s AND o.valid_to IS NULL)"),
        (VIO, ["v.plate_number_captured", "t.description"], "v.liable_owner_id = %(uid)s"),
        (REQ, ["v.plate_number", "r.declared_chassis_number"], "(r.requester_id = %(uid)s OR r.buyer_id = %(uid)s)"),
        (POL, ["po.certificate_code", "v.plate_number"], "po.buyer_id = %(uid)s"),
    ],
    REGISTRAR: [(VEH, ["v.plate_number"], "TRUE"), (REQ, ["v.plate_number", "r.declared_chassis_number"], "TRUE")],
    VIOLATION: [(VIO, ["v.plate_number_captured", "t.description"], "TRUE")],
    INSURANCE: [(CLM, ["v.plate_number", "po.certificate_code"], "pr.insurer_id = %(insurer)s"),
                (POL, ["po.certificate_code", "v.plate_number"], "pr.insurer_id = %(insurer)s")],
    ADMIN: [(USR, ["u.username", "u.full_name"], "TRUE")],
}


@router.get("/search")
def search(term: str = Query(..., alias="q", min_length=2, max_length=50), u=Depends(current_user)):
    args = {"uid": u["user_id"], "insurer": u["insurer_id"], "term": like(term.strip())}
    out = []
    with tx() as cur:
        for (kind, sql), columns, scope in SCOPES.get(u["role"], []):
            match = " OR ".join(f"{c} ILIKE %(term)s" for c in columns)
            rows = q(cur, f"{sql} WHERE {scope} AND ({match}) ORDER BY id DESC LIMIT 5", args)
            out += [{"kind": kind, **r} for r in rows]
    return out
