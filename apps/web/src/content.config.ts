import { defineCollection } from "astro:content";
import { glob } from "astro/loaders";
import { z } from "astro/zod";

import { postSchema } from "./content/schemas/posts";
import { mediaSchema } from "./content/schemas/media";
import { pinSchema } from "./content/schemas/pin";
import { albumSchema } from "./content/schemas/album";

const posts = defineCollection({
  loader: glob({
    // where the content comes from
    base: "../../content/posts",
    pattern: "**/*.{md,mdx}",
  }),
  schema: postSchema,
});

const media = defineCollection({
  loader: glob({
    pattern: "**/*.json",
    base: "../../content/media",
  }),
  schema: mediaSchema,
});

const pins = defineCollection({
  loader: glob({
    pattern: "**/*.{yaml,yml}",
    base: "../../content/pins",
  }),
  schema: pinSchema,
});

const albums = defineCollection({
  loader: glob({
    pattern: "**/*.{yaml,yml}",
    base: "../../content/albums",
  }),
  schema: albumSchema,
});

export const collections = {
  posts,
  media,
  pins,
  albums,
};
