import { Routes, Route, Navigate } from "react-router-dom";
import ProtectedRoute from "../../routes/ProtectedRoute";
import OwnerLayout from "../../layouts/OwnerLayout";
import { ROLES } from "../../constants/roles";
import LoginPage from "../../pages/auth/LoginPage";
import RegisterPage from "../../pages/auth/RegisterPage";
import ChangePasswordPage from "../../pages/account/ChangePasswordPage";
import AccountPage from "../../pages/account/AccountPage";
import HomePage from "../../pages/owner/HomePage";
import VehicleDetailPage from "../../pages/owner/VehicleDetailPage";
import MyViolationsPage from "../../pages/owner/MyViolationsPage";
import ViolationDetailPage from "../../pages/owner/ViolationDetailPage";
import RegisterVehiclePage from "../../pages/owner/RegisterVehiclePage";
import MyRequestsPage from "../../pages/owner/MyRequestsPage";
import RequestDetailPage from "../../pages/owner/RequestDetailPage";
import TransferPage from "../../pages/owner/TransferPage";
import MyPoliciesPage from "../../pages/owner/MyPoliciesPage";
import BuyPolicyPage from "../../pages/owner/BuyPolicyPage";
import PolicyDetailPage from "../../pages/owner/PolicyDetailPage";
import MyClaimsPage from "../../pages/owner/MyClaimsPage";
import NewClaimPage from "../../pages/owner/NewClaimPage";
import ClaimDetailPage from "../../pages/owner/ClaimDetailPage";
import UiKitPage from "../../pages/dev/UiKitPage";

// Cổng chủ xe (cổng 3000): có đăng ký, chỉ chứa trang của chủ xe. KHÔNG import trang quản lý ở đây,
// nếu không bản build của cổng này sẽ chứa luôn trang quản lý.
export default function OwnerRoutes() {
  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />

      {/* Trang xem thử thành phần dùng chung: chỉ có khi `npm run dev:owner` */}
      {import.meta.env.DEV && <Route element={<OwnerLayout />}><Route path="/ui-kit" element={<UiKitPage />} /></Route>}

      <Route element={<ProtectedRoute roles={[ROLES.OWNER]} />}>
        <Route element={<OwnerLayout />}>
          <Route path="/" element={<HomePage />} />
          <Route path="/vehicles/:id" element={<VehicleDetailPage />} />
          <Route path="/violations" element={<MyViolationsPage />} />
          <Route path="/violations/:id" element={<ViolationDetailPage />} />
          <Route path="/register-vehicle" element={<RegisterVehiclePage />} />
          <Route path="/requests" element={<MyRequestsPage />} />
          <Route path="/requests/:id" element={<RequestDetailPage />} />
          <Route path="/transfer/:vehicleId" element={<TransferPage />} />
          <Route path="/insurance" element={<MyPoliciesPage />} />
          <Route path="/insurance/buy" element={<BuyPolicyPage />} />
          <Route path="/insurance/:id" element={<PolicyDetailPage />} />
          <Route path="/claims" element={<MyClaimsPage />} />
          <Route path="/claims/new" element={<NewClaimPage />} />
          <Route path="/claims/:id" element={<ClaimDetailPage />} />
          <Route path="/account" element={<AccountPage />} />
          <Route path="/account/password" element={<ChangePasswordPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
