import { getCollection } from "astro:content";
import { ContentValidator } from "./content-validator";

export async function validateContent(): Promise<void> {
  const [posts, media, pins, albums] = await Promise.all([
    getCollection("posts"),
    getCollection("media"),
    getCollection("pins"),
    getCollection("albums"),
  ]);

  const validator = new ContentValidator({
    posts: posts.map((entry) => entry.data),
    media: media.map((entry) => entry.data),
    pins: pins.map((entry) => entry.data),
    albums: albums.map((entry) => entry.data),
  });

  validator.validate();
}
