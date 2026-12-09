import mdx from "@astrojs/mdx";
import { unified } from "@astrojs/markdown-remark";
import remarkMath from "remark-math";
import rehypeKatex from "rehype-katex";
import { defineConfig } from "astro/config";
import { rehypeWrapTables } from "@/plugins/rehype/wrap-tables";
import { fileURLToPath } from "node:url";
import { rehypeWrapCodeBlocks } from "@/plugins/rehype/wrap-code-blocks";

export default defineConfig({
  vite: {
    server: {
      fs: {
        allow: [
          fileURLToPath(new URL(".", import.meta.url)),
          fileURLToPath(new URL("../../conent", import.meta.url)),
          fileURLToPath(new URL("../../node_modules/katex", import.meta.url)),
        ],
      },
    },
  },
  site: "https://blog.abrahambankole.dev",
  output: "static",
  integrations: [mdx()],
  markdown: {
    processor: unified({
      remarkPlugins: [remarkMath],
      rehypePlugins: [rehypeKatex, rehypeWrapTables, rehypeWrapCodeBlocks],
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
