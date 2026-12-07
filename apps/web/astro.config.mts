import mdx from "@astrojs/mdx";
import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://blog.abrahambankole.dev",
  output: "static",
  integrations: [mdx()]
});
