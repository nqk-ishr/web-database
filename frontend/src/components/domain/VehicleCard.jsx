import { Link } from "react-router-dom";
import StatusBadge from "./StatusBadge";
import PolicyLine from "./PolicyLine";
import { VEHICLE_STATUS } from "../../constants/status";

export default function VehicleCard({ v }) {
  const normal = v.status === "normal";
  const violations = v.blocking_violations ?? v.unpaid_violations;    // đã xác minh + đã thông báo
  const blocked = violations > 0;
  return (
    <article className="card vehicle">
      <div className="row">
        <span className="plate">{v.plate_number}</span>
        <StatusBadge map={VEHICLE_STATUS} status={v.status} />
      </div>
      <p className="muted">{v.vehicle_type}, sản xuất {v.manufacture_year}</p>
      {normal && (violations > 0
        ? <p><Link className="bad-text" to={`/violations?vehicle_id=${v.vehicle_id}`}>{violations} vi phạm chưa hoàn tất</Link></p>
        : <p>Không có vi phạm chưa hoàn tất</p>)}
      {v.status === "stolen" && <p>Xe đã được ghi nhận mất cắp. Chờ cơ quan đăng ký xử lý.</p>}
      {v.status === "revoked" && <p>Đăng ký xe đã bị thu hồi.</p>}
      <PolicyLine policy={v.policy} />
      <div className="actions">
        <Link className="btn btn2" to={`/vehicles/${v.vehicle_id}`}>Chi tiết</Link>
        {normal && !blocked && <Link className="btn btn2" to={`/transfer/${v.vehicle_id}`}>Sang tên</Link>}
      </div>
    </article>
  );
}
