import { defineConfig } from "astro/config";

// The marketing site: static HTML, no client framework. The app itself lives
// in ../ui and is served separately (behind /app once authentication exists).
export default defineConfig({
  trailingSlash: "ignore",
  build: { format: "directory" },
  devToolbar: { enabled: false },
});
