import { NavLink, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { NAV } from "../constants/nav";
import { ROLES, ROLE_LABELS, PORTAL_TITLES } from "../constants/roles";

// Khung giao diện riêng của web chủ xe (cổng 3000): menu cố định của chủ xe.
export default function OwnerLayout() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const link = ({ isActive }) => (isActive ? "on" : undefined);
  return (
    <>
      <a className="skip" href="#main">Bỏ qua điều hướng</a>
      <header className="top">
        <span className="logo">QLPT Online · {PORTAL_TITLES.owner}</span>
        <nav className="nav" aria-label="Điều hướng chính">
          {NAV[ROLES.OWNER].map((i) => <NavLink key={i.to} to={i.to} end={i.end} className={link}>{i.label}</NavLink>)}
        </nav>
        {user && (
          <>
            <span className="muted">{user.full_name} · {ROLE_LABELS[user.role]}</span>
            <NavLink className="btn btn2 sm" to="/account/password">Đổi mật khẩu</NavLink>
            <button className="btn btn2 sm" type="button" onClick={() => { logout(); nav("/login", { replace: true }); }}>Đăng xuất</button>
          </>
        )}
      </header>
      <main id="main" className="wrap"><Outlet /></main>
    </>
  );
}
