import { Link } from "react-router-dom";
import { useAuth } from "../../auth/AuthContext";
import { useMyVehicles } from "../../hooks/useVehicles";
import { useMyRequests } from "../../hooks/useRequests";
import { useMyClaims } from "../../hooks/useClaims";
import { waitingForMe } from "../../utils/requests";
import VehicleCard from "../../components/domain/VehicleCard";
import { policyDaysLeft } from "../../components/domain/PolicyLine";
import { PageHeader } from "../../components/ui/Field";
import { Loading, ErrorBox, Empty } from "../../components/feedback/State";

export default function HomePage() {
  const { user } = useAuth();
  const { data, isLoading, error, refetch } = useMyVehicles();
  const { data: claims } = useMyClaims();
  const { data: requests } = useMyRequests();       // chỉ để hiện việc cần làm, lỗi không chặn trang
  if (isLoading) return <Loading />;
  if (error) return <ErrorBox error={error} onRetry={refetch} />;
  const unpaid = data.reduce((s, v) => s + (v.blocking_violations ?? v.unpaid_violations), 0);
  const needInfo = (claims ?? []).filter((c) => c.canSupplement).length;
  const incoming = (requests ?? []).filter((r) => waitingForMe(r, user.user_id)).length;

  // Xếp theo độ gấp: tiền phạt, bảo hiểm, rồi hồ sơ đang chờ
  const tasks = [
    unpaid > 0 && { key: "fine", tone: "bad", title: `${unpaid} vi phạm chưa hoàn tất`, note: "Xe còn vi phạm chưa hoàn tất sẽ không sang tên được.", to: "/violations", action: "Xem vi phạm" },
    ...data.filter((v) => v.status === "normal" && v.policy?.status === "active" && policyDaysLeft(v.policy) <= 30).map((v) => {
      const left = policyDaysLeft(v.policy);
      return { key: `ins${v.vehicle_id}`, tone: left < 0 ? "bad" : "warn", title: `Bảo hiểm xe ${v.plate_number} ${left < 0 ? "đã hết hạn" : `còn ${left} ngày`}`, to: `/insurance/buy?vehicle_id=${v.vehicle_id}`, action: "Gia hạn bảo hiểm" };
    }),
    needInfo > 0 && { key: "claim", tone: "warn", title: `${needInfo} yêu cầu bồi thường cần bổ sung`, to: "/claims", action: "Bổ sung thông tin" },
    incoming > 0 && { key: "transfer", tone: "warn", title: `${incoming} hồ sơ sang tên chờ bạn xác nhận`, note: "Bạn là bên mua.", to: "/requests", action: "Xem hồ sơ" },
  ].filter(Boolean);

  return (
    <>
      <PageHeader title="Xe của tôi" subtitle={`${data.length} xe đang đứng tên bạn`}
        actions={<Link className="btn btn2" to="/register-vehicle">Đăng ký xe mới</Link>} />
      {tasks.length > 0 && (
        <section className="card tasks" aria-labelledby="tasks-title">
          <h2 id="tasks-title">Việc cần làm ({tasks.length})</h2>
          <ul>
            {tasks.map((t, i) => (
              <li key={t.key} className={`task ${t.tone}-line`}>
                <div><b>{t.title}</b>{t.note && <p className="muted">{t.note}</p>}</div>
                <Link className={i === 0 ? "btn" : "btn btn2"} to={t.to}>{t.action}</Link>
              </li>
            ))}
          </ul>
        </section>
      )}
      {data.length === 0
        ? <Empty text="Bạn chưa có xe nào. Hãy đăng ký xe mới." />
        : <div className="grid">{data.map((v) => <VehicleCard key={v.vehicle_id} v={v} />)}</div>}
    </>
  );
}
