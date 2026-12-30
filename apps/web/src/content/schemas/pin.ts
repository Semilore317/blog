import { z } from "astro/zod";

import {
  dateSchema,
  httpUrlSchema,
  nonEmptyStringSchema,
  uuidSchema,
} from "./common";

const allowedEmbedHosts = {
  youtube: new Set([
    "youtube.com",
    "www.youtube.com",
    "m.youtube.com",
    "youtu.be",
  ]),
};

function isAllowedEmbedUrl(
  provider: keyof typeof allowedEmbedHosts,
  value: string,
): boolean {
  try {
    const url = new URL(value);

    return (
      url.protocol === "https:" && allowedEmbedHosts[provider].has(url.hostname)
    );
  } catch {
    return false;
  }
}

const pinBaseSchema = z.object({
  id: uuidSchema,

  date: dateSchema.optional(),

  title: nonEmptyStringSchema.optional(),
  caption: nonEmptyStringSchema.optional(),
  attribution: nonEmptyStringSchema.optional(),
});

const noteSchema = pinBaseSchema.extend({
  kind: z.literal("note"),

  body: nonEmptyStringSchema,
});

const quoteSchema = pinBaseSchema.extend({
  kind: z.literal("quote"),

  body: nonEmptyStringSchema,
});

const imagePinSchema = pinBaseSchema.extend({
  kind: z.literal("image"),

  mediaId: uuidSchema,
  body: nonEmptyStringSchema.optional(),
});

const videoPinSchema = pinBaseSchema.extend({
  kind: z.literal("video"),

  mediaId: uuidSchema,
  body: nonEmptyStringSchema.optional(),
});

const linkPreviewSchema = z.object({
  title: nonEmptyStringSchema.optional(),
  description: nonEmptyStringSchema.optional(),
  siteName: nonEmptyStringSchema.optional(),
  authorName: nonEmptyStringSchema.optional(),

  imageMediaId: uuidSchema.optional(),

  thumbnailUrl: httpUrlSchema
    .refine((value) => {
      const url = new URL(value);

      return (
        url.protocol === "https:" &&
        url.host === "i.ytimg.com" &&
        !url.username &&
        !url.password
      );
    }, "Expected a trusted YouTube thumbnail URL")
    .optional(),

  fetchedAt: dateSchema.optional(),
});

const linkPinSchema = pinBaseSchema.extend({
  kind: z.literal("link"),

  url: httpUrlSchema,
  body: nonEmptyStringSchema.optional(),

  preview: linkPreviewSchema.optional(),
});

const embedPinSchema = pinBaseSchema.extend({
  kind: z.literal("embed"),

  provider: z.enum(["youtube"]),
  url: httpUrlSchema,

  body: nonEmptyStringSchema.optional(),
  preview: linkPreviewSchema.optional(),
});

// a pin can be any of these types... hence a discriminated union
// similar to std::variant
export const pinSchema = z
  .discriminatedUnion("kind", [
    noteSchema,
    quoteSchema,
    imagePinSchema,
    videoPinSchema,
    linkPinSchema,
    embedPinSchema,
  ])
  .superRefine((pin, ctx) => {
    if (pin.kind === "embed" && !isAllowedEmbedUrl(pin.provider, pin.url)) {
      ctx.addIssue({
        code: "custom",
        path: ["url"],
        message: "Embed URL must belong to the declared provider",
      });
    }
  });

export type Pin = z.infer<typeof pinSchema>;
