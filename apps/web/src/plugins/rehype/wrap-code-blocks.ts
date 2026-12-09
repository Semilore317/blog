import type { Element, Root } from "hast";
import { SKIP, visit } from "unist-util-visit";

import { createIcon } from "./code-block-icons";

const languageLabels: Record<string, string> = {
  cpp: "C++",
  c: "C",
  csharp: "C#",
  javascript: "JavaScript",
  js: "JavaScript",
  typescript: "TypeScript",
  ts: "TypeScript",
  python: "Python",
  bash: "Bash",
  shell: "Shell",
  rust: "Rust",
  java: "Java",
  text: "Plain text",
  console: "Terminal",
  shellsession: "Terminal",
  sh: "Shell",
};

export function rehypeWrapCodeBlocks() {
  return (tree: Root) => {
    visit(tree, "element", (node, index, parent) => {
      if (node.tagName !== "pre" || index === undefined || !parent) {
        return;
      }

      const code = node.children.find(
        (child): child is Element =>
          child.type === "element" && child.tagName === "code",
      );

      if (!code) return;

      const language = String(node.properties.dataLanguage ?? "text");

      const label = languageLabels[language] ?? language;

      const wrapper: Element = {
        type: "element",
        tagName: "div",
        properties: {
          className: ["code-block"],
          dataLanguage: language,
        },
        children: [
          {
            type: "element",
            tagName: "div",
            properties: {
              className: ["code-block__toolbar"],
            },
            children: [
              {
                type: "element",
                tagName: "span",
                properties: {
                  className: ["code-block__language"],
                },
                children: [
                  {
                    type: "text",
                    value: label,
                  },
                ],
              },
              // Copy button
              {
                type: "element",
                tagName: "div",
                properties: {
                  className: ["code-block__controls"],
                },
                children: [
                  {
                    type: "element",
                    tagName: "button",
                    properties: {
                      className: ["code-block__theme"],
                      type: "button",
                      hidden: true,
                      ariaLabel: "Dark code theme",
                      ariaPressed: "false",
                    },
                    children: [createIcon("sun"), createIcon("moon")],
                  },
                  {
                    type: "element",
                    tagName: "button",
                    properties: {
                      className: ["code-block__copy"],
                      type: "button",
                      hidden: true,
                      ariaLabel: "Copy code",
                      title: "Copy code",
                    },
                    children: [
                      createIcon("copy"),
                      createIcon("check"),
                      createIcon("error"),
                    ],
                  },
                ],
              },
            ],
          },
          node,
        ],
      };

      parent.children[index] = wrapper;

      return SKIP;
    });
  };
}
