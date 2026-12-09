import mdx from "@astrojs/mdx";
import { unified } from "@astrojs/markdown-remark";
import { defineConfig } from "astro/config";

import { rehypeWrapTables } from "@/plugins/rehype/wrap-tables";

export default defineConfig({
  site: "https://blog.abrahambankole.dev",
  output: "static",
  integrations: [mdx()],
  markdown:{
    processor: unified({
      rehypePlugins: [rehypeWrapTables],
    }),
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
