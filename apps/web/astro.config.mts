import mdx from "@astrojs/mdx";
import { defineConfig } from "astro/config";

export default defineConfig({
  site: "https://blog.abrahambankole.dev",
  output: "static",
  integrations: [mdx()],
  markdown:{
    syntaxHighlight: "shiki",
    shikiConfig:{
      themes: {
        light: "github-light",
        dark: "github-dark",
      },
      defaultColor: false,
    },
  },
});
