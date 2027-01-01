import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const api = ["/auth", "/public", "/jds", "/cvs", "/screen", "/search", "/feedback", "/agent", "/stats", "/applications", "/health"];

export default defineConfig({
  plugins: [react()],
  build: { outDir: "../app/web/dist", emptyOutDir: true },
  // npm run dev: chạy song song uvicorn ở cổng 8000
  server: { proxy: Object.fromEntries(api.map((path) => [path, "http://127.0.0.1:8000"])) },
});
