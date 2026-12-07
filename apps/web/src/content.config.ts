import { defineCollection } from "astro:content";
import { glob } from "astro/loaders";
import { z } from "astro/zod";

import { postSchema } from "./content/schemas/posts";

const posts = defineCollection({
  loader: glob({ // where the content comes from
    base: "../../content/posts",
    pattern: "**/*.{md,mdx}",
  }),
  schema: postSchema,
});

export const collections = {
  posts,
};
