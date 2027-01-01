import { useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { search } from "../../api/search";
import { ROLES as R } from "../../constants/roles";
import Icon from "./Icon";

const KIND = { vehicle: "Xe", violation: "Vi phạm", request: "Hồ sơ", policy: "Hợp đồng", claim: "Bồi thường", user: "Tài khoản" };
const PATH = {
  [R.OWNER]: { vehicle: "/vehicles/", violation: "/violations/", request: "/requests/", policy: "/insurance/" },
  [R.REGISTRAR]: { vehicle: "/registrar/vehicles/", request: "/registrar/requests/" },
  [R.VIOLATION_OFFICER]: { violation: "/enforcement/violations/" },
  [R.INSURANCE_STAFF]: { claim: "/insurer/claims/", policy: "/insurer/policies?q=" },
  [R.ADMIN]: { user: "/admin/users/" },
};

// Nhân viên bảo hiểm không có trang chi tiết hợp đồng nên mở danh sách đã lọc.
// Hợp đồng chờ thanh toán chưa có số chứng nhận (title rỗng): lọc theo biển số (subtitle).
const linkTo = (role, r) => PATH[role][r.kind]
  + (r.kind === "policy" && role === R.INSURANCE_STAFF ? encodeURIComponent(r.title ?? r.subtitle) : r.id);

export default function SearchBox({ role }) {
  const [text, setText] = useState("");
  const q = text.trim();
  const { data, error, isFetching } = useQuery({ queryKey: ["search", role, q], queryFn: () => search(q), enabled: q.length >= 2 });
  return (
    <div className="search" role="search" onKeyDown={(e) => e.key === "Escape" && setText("")}>
      <Icon name="search" size={18} />
      <input type="search" value={text} onChange={(e) => setText(e.target.value)} aria-label="Tìm kiếm" placeholder="Tìm biển số, hồ sơ, hợp đồng…" maxLength={50} />
      {q.length >= 2 && (
        <ul className="drop results">
          {(data ?? []).map((r) => (
            <li key={r.kind + r.id}>
              <Link to={linkTo(role, r)} onClick={() => setText("")}>
                <b>{r.title ?? "Chưa có số chứng nhận"}</b><span className="muted">{KIND[r.kind]}: {r.subtitle}</span>
              </Link>
            </li>
          ))}
          {!data?.length && <li className="muted">{isFetching ? "Đang tìm…" : error ? "Không tìm kiếm được. Hãy thử lại." : "Không có kết quả."}</li>}
        </ul>
      )}
    </div>
  );
}
