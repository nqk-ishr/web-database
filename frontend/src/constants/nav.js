import { ROLES as R } from "./roles";

// Menu theo vai trò. Thêm mục mới ở đây khi một phần của giao diện hoàn thành.
export const NAV = {
  [R.OWNER]: [
    { to: "/", icon: "car", label: "Xe của tôi", end: true },
    { to: "/requests", icon: "folder", label: "Hồ sơ của tôi" },
    { to: "/insurance", icon: "shield", label: "Bảo hiểm" },
    { to: "/claims", icon: "money", label: "Bồi thường" },
    { to: "/violations", icon: "alert", label: "Vi phạm của tôi" },
  ],
  [R.REGISTRAR]: [
    { to: "/registrar/requests", icon: "folder", label: "Hồ sơ" },
    { to: "/registrar/vehicles", icon: "car", label: "Tra cứu xe" },
  ],
  [R.VIOLATION_OFFICER]: [
    { to: "/enforcement/violations", icon: "alert", label: "Vi phạm" },
    { to: "/enforcement/reports", icon: "chart", label: "Báo cáo" },
  ],
  [R.INSURANCE_STAFF]: [
    { to: "/insurer/claims", icon: "money", label: "Yêu cầu bồi thường" },
    { to: "/insurer/policies", icon: "shield", label: "Hợp đồng" },
    { to: "/insurer/reports", icon: "chart", label: "Báo cáo" },
  ],
  [R.ADMIN]: [
    { to: "/admin/users", icon: "users", label: "Tài khoản" },
    { to: "/admin/audit", icon: "list", label: "Nhật ký" },
    { to: "/admin/reports", icon: "chart", label: "Báo cáo" },
  ],
};
