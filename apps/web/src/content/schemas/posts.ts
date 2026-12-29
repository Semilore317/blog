import { z } from "astro/zod";
import {
  uuidSchema,
  slugSchema,
  nonEmptyStringSchema,
  dateSchema,
} from "./common";

export const postSchema = z
  .object({
    id: uuidSchema,
    slug: slugSchema,

    title: nonEmptyStringSchema,
    description: nonEmptyStringSchema.optional(),

    category: z.enum(["engineering", "personal"]),
    format: z.enum(["article", "vlog"]),

    publishedAt: dateSchema,
    updatedAt: dateSchema.optional(),

    status: z.enum(["draft", "published"]),

    cover: uuidSchema,
    hero: uuidSchema.optional(),

    tags: z.array(nonEmptyStringSchema).default([]),

    tableOfContents: z.boolean().default(true),
    codeTheme: z.enum(["light", "dark"]).default("light"),

    relatedPosts: z.array(uuidSchema).default([]),

    video: uuidSchema.optional(),
    transcript: nonEmptyStringSchema.optional(),
    showNotes: nonEmptyStringSchema.optional(),
  })
  .superRefine((post, ctx) => {
    // Vlogs do not have meaniing without a video
    if (post.format === "vlog" && !post.video) {
      ctx.addIssue({
        code: "custom",
        path: ["video"],
        message: "Vlogs must reference a primary video",
      });
    }

    if (post.format === "article" && !post.description) {
      ctx.addIssue({
        code: "custom",
        path: ["description"],
        message: "Articles must have a description",
      });
    }

    // chronological consistency
    if (post.updatedAt && post.updatedAt < post.publishedAt)
      ctx.addIssue({
        code: "custom",
        path: ["updatedAt"],
        message: "Update date cannot precede publication date",
      });

    if (new Set(post.relatedPosts).size !== post.relatedPosts.length)
      ctx.addIssue({
        code: "custom",
        path: ["relatedPosts"],
        message: "Related posts must be unique",
      });
  });

export type Post = z.infer<typeof postSchema>;
