import type { Element as HastElement } from "hast";

const iconPaths = {
  copy: [
    "M8 5V4a2 2 0 0 0-2-2H4a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h1",
    "M10 8h10a2 2 0 0 1 2 2v10a2 2 0 0 1-2 2H10a2 2 0 0 1-2-2V10a2 2 0 0 1 2-2Z",
  ],
  check: ["m5 12 4 4L19 6"],
  sun: [
    "M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z",
    "M12 2v2M12 20v2M4.93 4.93l1.42 1.42",
    "m17.65 17.65 1.42 1.42M2 12h2M20 12h2",
    "m4.93 19.07 1.42-1.42M17.65 6.35l1.42-1.42",
  ],
  moon: ["M20.9 13.35A9 9 0 0 1 10.65 3.1 9 9 0 1 0 20.9 13.35Z"],
  error: ["m6 6 12 12M18 6 6 18"],
};

export type IconName = keyof typeof iconPaths;

export function createIcon(name: IconName): HastElement {
  return {
    type: "element",
    tagName: "svg",
    properties: {
      viewBox: "0 0 24 24",
      width: 18,
      height: 18,
      fill: "none",
      stroke: "currentColor",
      strokeWidth: "1.5",
      strokeLinecap: "round",
      strokeLinejoin: "round",
      ariaHidden: "true",
      className: [`icon--${name}`],
    },
    children: iconPaths[name].map((d) => ({
      type: "element",
      tagName: "path",
      properties: { d },
      children: [],
    })),
  };
}
