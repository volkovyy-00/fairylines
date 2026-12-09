import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

const commit = process.env.RENDER_GIT_COMMIT ?? "";
const flBuild = commit ? commit.slice(0, 7) : "dev";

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
  server: {
    proxy: {
      "/api": { target: "https://fairylines.app", changeOrigin: true },
      "/live": { target: "https://fairylines.app", changeOrigin: true },
      "/chunks": { target: "https://fairylines.app", changeOrigin: true },
    },
  },
  preview: {
    proxy: {
      "/api": { target: "https://fairylines.app", changeOrigin: true },
      "/live": { target: "https://fairylines.app", changeOrigin: true },
      "/chunks": { target: "https://fairylines.app", changeOrigin: true },
    },
  },
});
