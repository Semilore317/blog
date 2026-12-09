import { getCollection, type CollectionEntry } from "astro:content";

import type { Media } from "../schemas/media";
import type { Post } from "../schemas/posts";
import { MediaService } from "./media-service";

export type ArticlePreviewData = {
  post: Post;
  cover: Extract<Media, { type: "image" }>;
};

export type AdjacentPosts = {
  previous: Post | null;
  next: Post | null;
};

export class PostService {
  private readonly entries: readonly CollectionEntry<"posts">[];
  private readonly mediaService: MediaService;

  private constructor(
    entries: readonly CollectionEntry<"posts">[],
    mediaService: MediaService,
  ) {
    this.entries = entries;
    this.mediaService = mediaService;
  }

  public getHeroImage(post: Post): Extract<Media, { type: "image" }> {
    return this.mediaService.getImageById(post.hero ?? post.cover);
  }

  public static async create(): Promise<PostService> {
    const [entries, mediaService] = await Promise.all([
      getCollection("posts"),
      MediaService.create(),
    ]);

    return new PostService(entries, mediaService);
  }

  public getPublishedEntries(
    category?: Post["category"],
  ): CollectionEntry<"posts">[] {
    return this.entries
      .filter(
        ({ data }) =>
          data.status === "published" &&
          (!category || data.category === category),
      )
      .sort(
        (first, second) =>
          second.data.publishedAt.getTime() - first.data.publishedAt.getTime(),
      );
  }

  public getAllPosts(): Post[]{
    return this.entries.map((entry) => entry.data);
  }

  public getPublishedPosts(category?: Post["category"]): Post[] {
    return this.getPublishedEntries(category).map((entry) => entry.data);
  }

  public getArticlePreviews(category?: Post["category"]): ArticlePreviewData[] {
    return this.getPublishedPosts(category).map((post) => ({
      post,
      cover: this.mediaService.getImageById(post.cover),
    }));
  }

  public getAdjacentPosts(postId: string): AdjacentPosts {
    const posts = this.getPublishedPosts();

    const index = posts.findIndex((post) => post.id === postId);

    if (index === -1) throw new Error(`Published post not found: ${postId}`);

    return {
      previous: posts[index + 1] ?? null,
      next: posts[index - 1] ?? null,
    };
  }
  public getRelatedPosts(post: Post): ArticlePreviewData[] {
    const publishedPosts = new Map(
      this.getPublishedPosts().map((publishedPost) => [
        publishedPost.id,
        publishedPost,
      ]),
    );

    const relatedPosts: ArticlePreviewData[] = [];

    for (const relatedId of post.relatedPosts) {
      const relatedPost = publishedPosts.get(relatedId);

      if (!relatedPost) {
        continue;
      }

      relatedPosts.push({
        post: relatedPost,
        cover: this.mediaService.getImageById(relatedPost.cover),
      });
    }

    return relatedPosts;
  }
}
