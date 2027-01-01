import { useEffect } from "react";
import { useSearchParams } from "react-router-dom";
import { usePolicyList } from "../../hooks/useStaff";
import PagedTable, { StatusTabs } from "../../components/staff/PagedTable";
import StatusBadge from "../../components/domain/StatusBadge";
import { PageHeader } from "../../components/ui/Field";
import { FilterBar, SearchInput, SelectFilter } from "../../components/ui/Filters";
import { POLICY_STATUS } from "../../constants/status";
import { date, money } from "../../utils/format";

const TABS = [
  { key: "all", label: "Tất cả" },
  ...["active", "pending_payment", "expired", "cancelled"].map((key) => ({ key, label: POLICY_STATUS[key].label })),
];
const SORT = [{ value: "newest", label: "Mới nhất trước" }, { value: "oldest", label: "Cũ nhất trước" }];

const COLUMNS = [
  { key: "policy_id", header: "Mã", render: (p) => `#${p.policy_id}` },
  { key: "certificate_code", header: "Giấy chứng nhận" },
  { key: "plate_number", header: "Biển số" },
  { key: "buyer_name", header: "Người mua" },
  { key: "product_name", header: "Gói bảo hiểm" },
  { key: "start_date", header: "Hiệu lực từ", render: (p) => date(p.start_date) },
  { key: "end_date", header: "Đến ngày", render: (p) => date(p.end_date) },
  { key: "premium", header: "Phí", render: (p) => money(p.premium) },
  // "Đã hết hạn" không phải trạng thái lưu trong CSDL: backend suy ra qua is_expired
  { key: "status", header: "Trạng thái", render: (p) => <StatusBadge map={POLICY_STATUS} status={p.is_expired ? "expired" : p.status} /> },
];

// Nhân viên bảo hiểm: hợp đồng của công ty mình (backend tự lọc theo công ty)
export default function PolicyListPage() {
  const [url] = useSearchParams();                 // mở từ ô tìm kiếm ở thanh trên: ?q=
  const list = usePolicyList({ status: "all", sort: "newest", q: url.get("q") ?? "" });
  useEffect(() => { if (url.get("q")) list.setFilter({ status: "all", q: url.get("q") }); }, [url]);
  const p = list.params;
  return (
    <>
      <PageHeader title="Hợp đồng bảo hiểm" subtitle="Danh sách hợp đồng của công ty bạn." />
      <StatusTabs tabs={TABS} value={p.status} onChange={(status) => list.setFilter({ status })} />
      <FilterBar>
        <SearchInput label="Tìm kiếm" placeholder="Biển số, mã giấy chứng nhận, tên…" value={p.q} onChange={(q) => list.setFilter({ q })} />
        <SelectFilter label="Sắp xếp" value={p.sort} options={SORT} onChange={(sort) => list.setFilter({ sort })} />
      </FilterBar>
      <PagedTable list={list} columns={COLUMNS} rowKey="policy_id" empty="Không có hợp đồng nào khớp bộ lọc." />
    </>
  );
}
