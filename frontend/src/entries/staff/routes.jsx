import { Routes, Route, Navigate } from "react-router-dom";
import ProtectedRoute from "../../routes/ProtectedRoute";
import StaffLayout from "../../layouts/StaffLayout";
import { useAuth } from "../../auth/AuthContext";
import { ROLES, homePath } from "../../constants/roles";
import LoginPage from "../../pages/auth/LoginPage";
import ChangePasswordPage from "../../pages/account/ChangePasswordPage";
import AccountPage from "../../pages/account/AccountPage";
import RequestQueuePage from "../../pages/registrar/RequestQueuePage";
import RequestReviewPage from "../../pages/registrar/RequestReviewPage";
import VehicleSearchPage from "../../pages/registrar/VehicleSearchPage";
import VehicleRecordPage from "../../pages/registrar/VehicleRecordPage";
import ViolationQueuePage from "../../pages/enforcement/ViolationQueuePage";
import ViolationReviewPage from "../../pages/enforcement/ViolationReviewPage";
import ViolationReportPage from "../../pages/reports/ViolationReportPage";
import ClaimQueuePage from "../../pages/insurer/ClaimQueuePage";
import ClaimReviewPage from "../../pages/insurer/ClaimReviewPage";
import PolicyListPage from "../../pages/insurer/PolicyListPage";
import InsuranceReportPage from "../../pages/reports/InsuranceReportPage";
import UsersPage from "../../pages/admin/UsersPage";
import UserDetailPage from "../../pages/admin/UserDetailPage";
import AuditLogPage from "../../pages/admin/AuditLogPage";
import AdminReportsPage from "../../pages/admin/AdminReportsPage";

// Mỗi vai trò một tiền tố đường dẫn (giữ nguyên như trước khi tách); đường dẫn lạ trong cổng quay về trang đầu của cổng.
const STAFF_PORTALS = [
  { role: ROLES.REGISTRAR, base: "/registrar", pages: [
    ["requests", <RequestQueuePage />], ["requests/:id", <RequestReviewPage />],
    ["vehicles", <VehicleSearchPage />], ["vehicles/:id", <VehicleRecordPage />],
  ] },
  { role: ROLES.VIOLATION_OFFICER, base: "/enforcement", pages: [
    ["violations", <ViolationQueuePage />], ["violations/:id", <ViolationReviewPage />],
    ["reports", <ViolationReportPage />],
  ] },
  { role: ROLES.INSURANCE_STAFF, base: "/insurer", pages: [
    ["claims", <ClaimQueuePage />], ["claims/:id", <ClaimReviewPage />],
    ["policies", <PolicyListPage />], ["reports", <InsuranceReportPage />],
  ] },
  { role: ROLES.ADMIN, base: "/admin", pages: [
    ["users", <UsersPage />], ["users/:id", <UserDetailPage />],
    ["audit", <AuditLogPage />], ["reports", <AdminReportsPage />],
  ] },
];

// "/" của cổng quản lý: chưa đăng nhập thì sang /login, đã đăng nhập thì về trang đầu của vai trò.
function PortalHome() {
  const { user } = useAuth();
  return <Navigate to={user ? homePath(user.role) : "/login"} replace />;
}

// Cổng quản lý (cổng 3001): không có trang đăng ký, tài khoản cán bộ do quản trị viên tạo.
export default function StaffRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/" element={<PortalHome />} />

      <Route element={<ProtectedRoute />}>
        <Route element={<StaffLayout />}>
          <Route path="/account" element={<AccountPage />} />
          <Route path="/account/password" element={<ChangePasswordPage />} />
        </Route>
      </Route>

      {STAFF_PORTALS.map(({ role, base, pages }) => (
        <Route key={role} element={<ProtectedRoute roles={[role]} />}>
          <Route path={base} element={<StaffLayout />}>
            {pages.map(([path, el]) => <Route key={path} path={path} element={el} />)}
            <Route index element={<Navigate to={`${base}/${pages[0][0]}`} replace />} />
            <Route path="*" element={<Navigate to={`${base}/${pages[0][0]}`} replace />} />
          </Route>
        </Route>
      ))}

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
