import { useEffect, useState } from "react";
import { useViolationReport } from "../../hooks/useStaff";
import { useUnpaidFinesPage } from "../../hooks/useUnpaidFinesPage";
import ReportTable from "../../components/staff/ReportTable";
import { PageHeader } from "../../components/ui/Field";
import { DateRange, FilterBar } from "../../components/ui/Filters";
import { ErrorBox, Loading } from "../../components/feedback/State";
import { VIOLATION_STATUS } from "../../constants/status";
import { money } from "../../utils/format";
import { clean } from "../../utils/params";

const UNPAID_PAGE_SIZE = 100;

const count = (n) => new Intl.NumberFormat("vi-VN").format(n ?? 0);

function Pager({ page, pages, busy, onPage }) {
  if (pages <= 1) return null;
  const button = (label, target) => (
    <button
      className="btn btn2 sm"
      type="button"
      disabled={busy || target < 1 || target > pages || target === page}
      onClick={() => onPage(target)}
    >
      {label}
    </button>
  );
  return (
    <nav aria-label="Phân trang" style={{ display: "flex", flexWrap: "wrap", gap: 8, alignItems: "center", marginTop: 12 }}>
      {button("Trang đầu", 1)}
      {button("Trước", page - 1)}
      <span className="muted" aria-live="polite">
        {busy ? "Đang tải…" : `Trang ${count(page)} / ${count(pages)}`}
      </span>
      {button("Sau", page + 1)}
      {button("Trang cuối", pages)}
    </nav>
  );
}

// Báo cáo 1: vi phạm và tiền phạt theo loại lỗi / tháng / trạng thái. Báo cáo 2: xe và chủ xe còn phạt chưa nộp.
export default function ViolationReportPage({ embedded = false }) {
  const [range, setRange] = useState({ from_date: "", to_date: "" });
  const report = useViolationReport(clean(range));
  const [page, setPage] = useState(1);
  const unpaid = useUnpaidFinesPage(page, UNPAID_PAGE_SIZE);
  // số trang có thể giảm sau khi người khác nộp phạt: quay về trang cuối còn dữ liệu
  const pages = unpaid.data?.pages ?? 0;
  useEffect(() => {
    if (!unpaid.isFetching && pages > 0 && page > pages) setPage(pages);
  }, [unpaid.isFetching, pages, page]);
  const r = report.data;
  const sumCols = (first) => [
    first,
    { key: "violations", header: "Số vi phạm", format: count, bar: true },
    { key: "total_fine", header: "Tổng tiền phạt", format: money, num: true },
  ];

  return (
    <>
      {!embedded && (
        <PageHeader
          title="Báo cáo vi phạm"
          subtitle="Số liệu lấy trực tiếp từ CSDL tại thời điểm xem."
        />
      )}
      {embedded && <h2>Vi phạm và tiền phạt</h2>}
      <FilterBar>
        <DateRange
          from={range.from_date}
          to={range.to_date}
          onChange={(patch) => setRange((x) => ({ ...x, ...patch }))}
        />
        {(range.from_date || range.to_date) && (
          <button
            className="btn btn2 sm"
            type="button"
            onClick={() => setRange({ from_date: "", to_date: "" })}
          >
            Bỏ lọc ngày
          </button>
        )}
      </FilterBar>
      {report.isLoading ? (
        <Loading />
      ) : report.error ? (
        <ErrorBox error={report.error} onRetry={report.refetch} />
      ) : (
        <>
          <div className="grid">
            <ReportTable
              title="Theo trạng thái"
              rows={r.by_status}
              rowKey="status"
              columns={sumCols({
                key: "status",
                header: "Trạng thái",
                format: (s) => VIOLATION_STATUS[s]?.label ?? s,
              })}
            />
            <ReportTable
              title="Theo loại lỗi"
              rows={r.by_type}
              rowKey="violation_type"
              columns={sumCols({ key: "violation_type", header: "Mã lỗi" })}
            />
          </div>
          <ReportTable
            title="Theo tháng"
            rows={r.by_month}
            rowKey="month"
            columns={sumCols({ key: "month", header: "Tháng" })}
          />
        </>
      )}
      {unpaid.isLoading ? (
        <Loading />
      ) : unpaid.error ? (
        <ErrorBox error={unpaid.error} onRetry={unpaid.refetch} />
      ) : (
        <ReportTable
          title="Xe và chủ xe còn phạt chưa nộp"
          note={`Vi phạm Đã xác minh hoặc Đã thông báo; phạt trễ tính đến hôm nay. Tổng ${count(unpaid.data.total)} dòng.`}
          rows={unpaid.data.items}
          footer={
            <Pager
              page={unpaid.data.page}
              pages={unpaid.data.pages}
              busy={unpaid.isFetching}
              onPage={setPage}
            />
          }
          columns={[
            { key: "plate_number", header: "Biển số" },
            { key: "owner", header: "Chủ xe chịu phạt" },
            {
              key: "violations",
              header: "Số vi phạm",
              num: true,
              format: count,
            },
            {
              key: "overdue_violations",
              header: "Quá hạn",
              num: true,
              format: (n) =>
                n > 0 ? <span className="badge bad">{n}</span> : 0,
            },
            {
              key: "total_fine",
              header: "Tiền phạt",
              format: money,
              bar: true,
              max: unpaid.data.max_total_fine,
            },
            { key: "late_fee", header: "Phạt trễ", num: true, format: money },
          ]}
        />
      )}
    </>
  );
}
