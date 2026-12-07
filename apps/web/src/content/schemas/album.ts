import { z } from "astro/zod";
import {
  dateSchema,
  nonEmptyStringSchema,
  slugSchema,
  uuidSchema,
} from "./common";

export const albumSchema = z
  .object({
    id: uuidSchema,
    slug: slugSchema,
    title: nonEmptyStringSchema,

    cover: uuidSchema,
    mediaIds: z.array(uuidSchema).min(1),

    date: dateSchema.optional(),
    description: nonEmptyStringSchema.optional(),
    location: nonEmptyStringSchema.optional(),
  })
  .superRefine((album, ctx) => {
    if (new Set(album.mediaIds).size !== album.mediaIds.length) {
      ctx.addIssue({
        code: "custom",
        path: ["mediaIds"],
        message: "Album media references must be unique",
      });
    }

    if (!album.mediaIds.includes(album.cover)) {
      ctx.addIssue({
        code: "custom",
        path: ["cover"],
        message: "Album cover must belong to the album",
      });
    }
  });

export type Album = z.infer<typeof albumSchema>;
