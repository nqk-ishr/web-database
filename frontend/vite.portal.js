import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";

// Cổng khi chạy `npm run dev:*` (trong Docker/nginx mỗi cổng ra cổng 3000 và 3001 của máy chủ)
const DEV_PORTS = { owner: 3000, staff: 3001 };

// Mỗi cổng có thư mục gốc riêng (owner/ hoặc staff/, chứa index.html) nhưng dùng chung mã trong src/.
export const portalConfig = (portal) => defineConfig({
  root: portal,
  envDir: "..",                      // vẫn đọc .env.development / .env.production ở frontend/
  publicDir: "../public",
  cacheDir: `../node_modules/.vite-${portal}`,      // chạy dev:owner và dev:staff cùng lúc không ghi đè cache của nhau
  plugins: [react()],
  server: { host: true, port: DEV_PORTS[portal], strictPort: true, fs: { allow: [".."] } },
  preview: { port: DEV_PORTS[portal], strictPort: true },
  build: { outDir: `../dist/${portal}`, emptyOutDir: true },
});
