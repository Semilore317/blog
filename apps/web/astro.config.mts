import mdx from "@astrojs/mdx";
import { unified } from "@astrojs/markdown-remark";
import { defineConfig } from "astro/config";
import { rehypeWrapTables } from "@/plugins/rehype/wrap-tables";

import { rehypeWrapCodeBlocks } from "@/plugins/rehype/wrap-code-blocks";

export default defineConfig({
  site: "https://blog.abrahambankole.dev",
  output: "static",
  integrations: [mdx()],
  markdown: {
    processor: unified({
      rehypePlugins: [rehypeWrapTables, rehypeWrapCodeBlocks],
    }),
    syntaxHighlight: "shiki",
    shikiConfig: {
      themes: {
        light: "rose-pine-dawn",
        dark: "rose-pine",
      },
      defaultColor: false,
    },
  },
});
