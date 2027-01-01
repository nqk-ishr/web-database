import { api, call } from "./client";
import { mockVehicles, wait } from "./mockData";

export const search = (q) => call(async () => api.get("/search", { params: { q } }),
  () => wait(mockVehicles().filter((v) => v.plate_number.toLowerCase().includes(q.toLowerCase()))
    .map((v) => ({ kind: "vehicle", id: v.vehicle_id, title: v.plate_number, subtitle: v.vehicle_type }))));
