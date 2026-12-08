import { getCollection } from "astro:content";

import type { Media } from "../schemas/media";
import type { Post } from "../schemas/posts";
import { MediaService } from "./media-service";
import { ZodFirstPartyTypeKind } from "astro:schema";

export type ArticlePreviewData = {
  post: Post;
  cover: Extract<Media, { type: "image" }>;
};

export class PostService {
  private readonly posts: readonly Post[];
  private readonly mediaService: MediaService;

  private constructor(posts: readonly Post[], mediaService: MediaService) {
    this.posts = posts;
    this.mediaService = mediaService;
  }

  public static async create(): Promise<PostService> {
    const [entries, mediaService] = await Promise.all([
      getCollection("posts"),
      MediaService.create(),
    ]);

    return new PostService(
      entries.map((entry) => entry.data),
      mediaService,
    );
  }

  public getPublishedPosts(category?: Post["category"]): Post[] {
    return this.posts
      .filter((post) => {
        return (
          post.status === "published" &&
          (!category || post.category === category)
        );
      })
      .sort(
        (first, second) =>
          second.publishedAt.getTime() - first.publishedAt.getTime(),
      );
  }

  public getArticlePreviews(category?: Post["category"]): ArticlePreviewData[] {
    return this.getPublishedPosts(category).map((post) => ({
      post,
      cover: this.mediaService.getImageById(post.cover),
    }));
  }
}
