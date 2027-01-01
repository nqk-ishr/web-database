import { useCallback, useEffect, useState } from "react";
import { getUnpaidFinesPage } from "../api/staff";

// Một trang của báo cáo phạt chưa nộp. `data.max_total_fine` là số tiền lớn nhất của CẢ báo cáo (dòng đầu
// trang 1, vì backend sắp theo tiền giảm dần), để thanh tỷ lệ giữa các trang cùng một thang đo.
export function useUnpaidFinesPage(page, size) {
  const [state, setState] = useState({ data: undefined, error: null, isFetching: true });
  const [attempt, setAttempt] = useState(0);
  const refetch = useCallback(() => setAttempt((n) => n + 1), []);

  useEffect(() => {
    let stale = false; // bỏ kết quả về muộn của trang đã rời đi
    setState((s) => ({ ...s, error: null, isFetching: true }));
    Promise.all([
      getUnpaidFinesPage({ page, size }),
      page > 1 ? getUnpaidFinesPage({ page: 1, size: 1 }) : null,
    ])
      .then(([data, top]) => {
        if (stale) return;
        const max = (top ?? data).items[0]?.total_fine;
        setState({ data: { ...data, max_total_fine: Number(max) || 0 }, error: null, isFetching: false });
      })
      .catch((error) => {
        if (!stale) setState((s) => ({ ...s, error, isFetching: false }));
      });
    return () => {
      stale = true;
    };
  }, [page, size, attempt]);

  return { ...state, isLoading: state.isFetching && !state.data, refetch };
}
