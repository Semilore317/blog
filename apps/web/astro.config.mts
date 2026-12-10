import mdx from "@astrojs/mdx";
import { unified } from "@astrojs/markdown-remark";
import remarkMath from "remark-math";
import rehypeMermaid from "rehype-mermaid";
import rehypeKatex from "rehype-katex";
import { defineConfig } from "astro/config";
import { rehypeWrapTables } from "@/plugins/rehype/wrap-tables";
import { fileURLToPath } from "node:url";
import { rehypeWrapCodeBlocks } from "@/plugins/rehype/wrap-code-blocks";
import { isConstructorDeclaration } from "typescript";

const mermaidOptions: NonNullable<Parameters<typeof rehypeMermaid>[0]> = {
  strategy: "img-svg",

  errorFallback: (element, _diagram, error) => {
    if (process.env.CI) {
      throw error;
    }

    console.warn("Mermaid rendering failed:", error);
    return element;
  },
};

export default defineConfig({
  vite: {
    server: {
      fs: {
        allow: [
          fileURLToPath(new URL(".", import.meta.url)),
          fileURLToPath(new URL("../../content", import.meta.url)),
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
      rehypePlugins: [
        rehypeKatex,
        [rehypeMermaid, mermaidOptions],
        rehypeWrapTables,
        rehypeWrapCodeBlocks,
      ],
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
