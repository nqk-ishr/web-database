import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { me } from "../../api/auth";
import { ROLE_LABELS } from "../../constants/roles";
import { PageHeader } from "../../components/ui/Field";
import { Loading, ErrorBox } from "../../components/feedback/State";

// Trang chỉ xem
export default function AccountPage() {
  const { data: u, isLoading, error, refetch } = useQuery({ queryKey: ["me"], queryFn: me });
  if (isLoading) return <Loading />;
  if (error) return <ErrorBox error={error} onRetry={refetch} />;
  return (
    <>
      <PageHeader title="Thông tin tài khoản" />
      <section className="card">
        <dl className="kv">
          {[["Họ tên", u.full_name], ["Tên đăng nhập", u.username], ["Vai trò", ROLE_LABELS[u.role]], ["Điện thoại", u.phone], ["Email", u.email]]
            .map(([k, v]) => <div key={k} style={{ display: "contents" }}><dt>{k}</dt><dd>{v || "Chưa có"}</dd></div>)}
        </dl>
        <Link className="btn btn2" style={{ alignSelf: "flex-start" }} to="/account/password">Đổi mật khẩu</Link>
      </section>
    </>
  );
}
