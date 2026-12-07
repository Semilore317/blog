import { z } from "astro/zod";

export const uuidSchema = z.string().uuid();

export const slugSchema = z.string().regex(
  /^[a-z0-9]+(?:-[a-z0-9]+)*$/,
  "Slug must contain lowercase alphanumeric words separated by hyphens."
)

export const nonEmptyStringSchema = z.string().trim().min(1);

export const dateSchema = z.coerce.date();