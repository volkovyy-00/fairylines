import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const commit = process.env.RENDER_GIT_COMMIT ?? "";
const flBuild = commit ? commit.slice(0, 7) : "dev";
// Local dev/preview API target; override with FL_API_ORIGIN=https://… npm run dev
const apiOrigin = process.env.FL_API_ORIGIN ?? "https://fairylines.app";
const apiProxy = {
  "/api": { target: apiOrigin, changeOrigin: true },
  "/live": { target: apiOrigin, changeOrigin: true },
  "/chunks": { target: apiOrigin, changeOrigin: true },
};

export default defineConfig({
  plugins: [
    react(),
    tailwindcss(),
    {
      name: "fl-build-meta",
      transformIndexHtml(html) {
        if (html.includes('name="fl-build"')) {
          return html.replace(
            /<meta\s+name="fl-build"\s+content="[^"]*"\s*\/?>/,
            `<meta name="fl-build" content="${flBuild}" />`,
          );
        }
        return html.replace(
          /<head>/i,
          `<head>\n    <meta name="fl-build" content="${flBuild}" />`,
        );
      },
    },
  ],
  // Local demo against the live API (no event facts in the client).
  server: { proxy: apiProxy },
  preview: { proxy: apiProxy },
});
