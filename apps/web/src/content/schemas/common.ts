import { z } from "astro/zod";

export const uuidSchema = z.string().uuid();

export const slugSchema = z
  .string()
  .regex(
    /^[a-z0-9]+(?:-[a-z0-9]+)*$/,
    "Slug must contain lowercase alphanumeric words separated by hyphens.",
  );

export const httpUrlSchema = z
  .string()
  .url()
  .refine(
    (value) => {
      try {
        const url = new URL(value);

        return (
          (url.protocol === "http:" || url.protocol === "https:") &&
          !url.username &&
          !url.password
        );
      } catch {
        return false;
      }
    },
    {
      message: "URL must be HTTP or HTTPS without credentials",
    },
  );

export const nonEmptyStringSchema = z.string().trim().min(1);
export const dateSchema = z.coerce.date();
