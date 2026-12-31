// Icon tự vẽ (nét 1.8, khung 24x24)
const P = {
  car: "M3 16v-4l2-5h14l2 5v4H3zm0-4h18M6 16v3m12-3v3",
  folder: "M3 6h6l2 3h10v10H3V6z",
  shield: "M12 3l8 3v6c0 5-4 8-8 9-4-1-8-4-8-9V6l8-3zm-3 9l2 2 4-4",
  money: "M3 6h18v12H3V6zm9 3a3 3 0 100 6 3 3 0 000-6z",
  alert: "M12 4l9 16H3L12 4zm0 6v4m0 3v.01",
  search: "M11 4a7 7 0 100 14 7 7 0 000-14zm5 12l4 4",
  chart: "M4 20V4m0 16h16M8 16v-5m5 5V8m5 8v-8",
  users: "M9 5a3.5 3.5 0 100 7 3.5 3.5 0 000-7zM3 20c0-4 3-5 6-5s6 1 6 5m1-9a3 3 0 000-6m2 15c0-3-1-4-3-5",
  list: "M9 6h11M9 12h11M9 18h11M4 6h.01M4 12h.01M4 18h.01",
  menu: "M4 6h16M4 12h16M4 18h16",
  left: "M15 5l-7 7 7 7", right: "M9 5l7 7-7 7", down: "M6 9l6 6 6-6",
};
export default function Icon({ name, size = 20 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8"
      strokeLinecap="round" strokeLinejoin="round" aria-hidden="true"><path d={P[name] ?? P.list} /></svg>
  );
}
