import type { Element, Root } from "hast";
import { SKIP, visit } from "unist-util-visit";

export function rehypeWrapTables(){
  return (tree: Root) => {
    visit(tree, "element", (node, index, parent) => {
      if(
        node.tagName !== "table" ||
        index === undefined ||
        !parent
      ){
        return;
      }

      const wrapper: Element ={
        type: "element",
        tagName: "div",
        properties: {
          className: ["table-scroll"],
          tabIndex: 0,
          role: "region",
          ariaLabel: "Scrollable table",
        },
        children: [node],
      };

      parent.children[index] = wrapper;

      return SKIP;
    });
  }
}
