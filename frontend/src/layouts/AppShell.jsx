import { useEffect, useState } from "react";
import { Link, NavLink, Outlet, useLocation, useNavigate } from "react-router-dom";
import { useAuth } from "../auth/AuthContext";
import { NAV } from "../constants/nav";
import { ROLE_LABELS } from "../constants/roles";
import Icon from "../components/ui/Icon";
import SearchBox from "../components/ui/SearchBox";

// Khung chung của hai cổng: thanh trên, menu trái thu gọn được, nội dung.
export default function AppShell() {
  const { user, logout } = useAuth();
  const nav = useNavigate();
  const { pathname } = useLocation();
  const [mini, setMini] = useState(() => localStorage.getItem("sidebar") === "mini");
  const [open, setOpen] = useState(false);       // menu trượt trên điện thoại
  const [account, setAccount] = useState(false);
  useEffect(() => { setOpen(false); setAccount(false); }, [pathname]);
  const toggle = () => { localStorage.setItem("sidebar", mini ? "full" : "mini"); setMini(!mini); };
  const items = (user && NAV[user.role]) || [];
  return (
    <div className={`shell${mini ? " mini" : ""}${open ? " open" : ""}`}>
      <a className="skip" href="#main">Bỏ qua điều hướng</a>
      <header className="bar">
        <button type="button" className="icon-btn burger" aria-label="Mở menu" aria-expanded={open} onClick={() => setOpen(!open)}><Icon name="menu" /></button>
        <Link to="/" className="logo">QLPT Online</Link>
        <SearchBox role={user?.role} />
        {user && (
          <div className="account" onKeyDown={(e) => e.key === "Escape" && setAccount(false)}
            onBlur={(e) => !e.currentTarget.contains(e.relatedTarget) && setAccount(false)}>
            <button type="button" className="account-btn" aria-expanded={account} onClick={() => setAccount(!account)}>
              <span className="avatar">{user.full_name.trim().split(" ").pop()[0]}</span>
              <span className="name">{user.full_name}</span><Icon name="down" size={16} />
            </button>
            {account && (
              <div className="drop">
                <p className="muted">{ROLE_LABELS[user.role]}</p>
                <Link to="/account">Thông tin tài khoản</Link>
                <button type="button" onClick={() => { logout(); nav("/login", { replace: true }); }}>Đăng xuất</button>
              </div>
            )}
          </div>
        )}
      </header>
      <nav className="side" aria-label="Điều hướng chính">
        {items.map((i) => (
          <NavLink key={i.to} to={i.to} end={i.end} data-tip={i.label} aria-label={i.label}>
            <Icon name={i.icon} /><span>{i.label}</span>
          </NavLink>
        ))}
        <button type="button" className="icon-btn collapse" onClick={toggle} aria-label={mini ? "Mở rộng menu" : "Thu gọn menu"}>
          <Icon name={mini ? "right" : "left"} />
        </button>
      </nav>
      <main id="main" className="wrap"><Outlet /></main>
    </div>
  );
}
