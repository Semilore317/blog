import { z } from "astro/zod";
import { dateSchema, nonEmptyStringSchema, uuidSchema } from "./common";

const sha256Schema = z.string().regex(/^[0-9a-f]{64}$/);

const mediaBaseSchema = z.object({
  id: uuidSchema,

  source: nonEmptyStringSchema,
  version: z.number().int().positive(),

  alternativeText: nonEmptyStringSchema,
  caption: nonEmptyStringSchema.optional(),

  attribution: nonEmptyStringSchema.optional(),
  rights: nonEmptyStringSchema,

  captureDate: dateSchema.optional(),
  publicLocation: nonEmptyStringSchema.optional(),
  galleryVisible: z.boolean().default(false),

  assetVersion: sha256Schema.optional(),
});

const dimensionsSchema = z.object({
  width: z.number().int().positive(),
  height: z.number().int().positive(),
});

type Dimensions = z.infer<typeof dimensionsSchema>;

function hasMatchingAspectRatio(
  original: Dimensions,
  variant: Dimensions,
): boolean {
  const originalRatio = original.width / original.height;
  const variantRatio = variant.width / variant.height;

  const relativeDifference =
    Math.abs(originalRatio - variantRatio) / originalRatio;

  return relativeDifference <= 0.01;
}

const imageVariantSchema = z.object({
  path: nonEmptyStringSchema,

  format: z.enum(["avif", "webp", "jpeg", "png"]),

  dimensions: dimensionsSchema,
  sizeBytes: z.number().int().positive(),

  checksum: sha256Schema.optional(),
});

const imageSchema = mediaBaseSchema.extend({
  type: z.literal("image"),
  dimensions: dimensionsSchema,

  variants: z.array(imageVariantSchema).min(1),
});

const progressiveVideoVariantSchema = z.object({
  delivery: z.literal("progressive"),
  format: z.literal("mp4"),

  path: nonEmptyStringSchema,
  dimensions: dimensionsSchema,
  sizeBytes: z.number().int().positive(),

  checksum: sha256Schema.optional(),
});

const adaptiveVideoVariantSchema = z.object({
  delivery: z.literal("adaptive"),
  format: z.literal("hls"),

  playlistPath: nonEmptyStringSchema,
  sizeBytes: z.number().int().positive(),
  checksum: sha256Schema,

  dependencies: z
    .array(
      z.object({
        path: nonEmptyStringSchema,
        sizeBytes: z.number().int().positive(),
        checksum: sha256Schema,
      }),
    )
    .min(1),
});

const videoVariantSchema = z.discriminatedUnion("delivery", [
  progressiveVideoVariantSchema,
  adaptiveVideoVariantSchema,
]);

const captionTrackSchema = z.object({
  path: nonEmptyStringSchema,
  language: nonEmptyStringSchema,
  label: nonEmptyStringSchema,

  format: z.literal("vtt"),
  default: z.boolean().default(false),

  checksum: sha256Schema.optional(),
});

const videoSchema = mediaBaseSchema.extend({
  type: z.literal("video"),
  dimensions: dimensionsSchema,
  durationSeconds: z.number().positive(),

  variants: z.array(videoVariantSchema).min(1),

  poster: imageVariantSchema,

  containsSpeech: z.boolean(),
  captionTracks: z.array(captionTrackSchema).default([]),
});

export const mediaSchema = z
  .discriminatedUnion("type", [imageSchema, videoSchema])
  .superRefine((media, ctx) => {
    for (const [index, variant] of media.variants.entries()) {
      if (
        "dimensions" in variant &&
        !hasMatchingAspectRatio(media.dimensions, variant.dimensions)
      ) {
        ctx.addIssue({
          code: "custom",
          path: ["variants", index, "dimensions"],
          message:
            "Variant dimensions must match the aspect ratio of the original media.",
        });
      }
    }

    if (media.type == "video") {
      if (media.containsSpeech && media.captionTracks.length === 0) {
        ctx.addIssue({
          code: "custom",
          path: ["captionTracks"],
          message: "Videos containing speech require captions",
        });
      }

      const defaultTracks = media.captionTracks.filter(
        (track) => track.default,
      );

      if (defaultTracks.length > 1) {
        ctx.addIssue({
          code: "custom",
          path: ["captionTracks"],
          message: "Only one caption track may be the default",
        });
      }
    }
  });

export type Media = z.infer<typeof mediaSchema>;
