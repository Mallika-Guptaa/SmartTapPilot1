import { defineConfig } from "vitest/config";
import react from "@vitejs/plugin-react";

function normalizeBasePath(value: string): string {
  const trimmed = value.trim();
  if (!trimmed || trimmed === "/") {
    return "/";
  }
  return `/${trimmed.replace(/^\/+|\/+$/g, "")}/`;
}

export default defineConfig(({ command }) => {
  const defaultBasePath = command === "serve" ? "/" : "/apps/smarttap/pilot1/";
  const publicBasePath = normalizeBasePath(process.env.VITE_PUBLIC_BASE_PATH ?? defaultBasePath);
  const publicPrefix = publicBasePath === "/" ? "" : publicBasePath.slice(0, -1);
  const publicApiPath = `${publicPrefix}/api`;

  return {
    base: publicBasePath,
    plugins: [react()],
    build: {
      emptyOutDir: true,
    },
    server: {
      proxy: {
        [publicApiPath]: {
          target: "http://127.0.0.1:8000",
          changeOrigin: true,
          rewrite: (path: string) => (publicPrefix ? path.replace(publicPrefix, "") : path),
        },
      },
    },
    test: {
      environment: "jsdom",
      setupFiles: "./src/test/setup.ts",
      globals: true,
    },
  };
});
