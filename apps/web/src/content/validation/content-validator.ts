import type { Post } from "../schemas/posts";
import type { Media } from "../schemas/media";
import type { Pin } from "../schemas/pin";
import type { Album } from "../schemas/album";
import { IdentityIndex } from "./identity-index";
import media from "astro/runtime/client/media.js";
import { positionHighlight } from "astro/runtime/client/dev-toolbar/apps/utils/highlight.js";

type EditorialContent = {
  posts: readonly Post[];
  media: readonly Media[];
  pins: readonly Pin[];
  albums: readonly Album[];
};

export class ContentValidator {
  private readonly content: EditorialContent;

  private readonly postIndex: IdentityIndex<Post>;
  private readonly mediaIndex: IdentityIndex<Media>;
  private readonly pinIndex: IdentityIndex<Pin>;
  private readonly albumIndex: IdentityIndex<Album>;

  constructor(content: EditorialContent) {
    this.content = content;

    this.postIndex = new IdentityIndex(content.posts, "posts");
    this.mediaIndex = new IdentityIndex(content.media, "media");
    this.pinIndex = new IdentityIndex(content.pins, "pins");
    this.albumIndex = new IdentityIndex(content.albums, "albums");
  }

  public validate(): void {
    this.validatePosts();
    this.validatePins();
    this.validateAlbums();
  }

  private requireMedia(
    id: string,
    context: string,
    expectedType?: Media["type"],
  ): Media {
    const media = this.mediaIndex.get(id);

    if (!media) {
      throw new Error(`${context}: Media ${id} does not exist`);
    }

    if (expectedType && media.type !== expectedType) {
      throw new Error(
        `${context}: Expected ${expectedType}, found ${media.type}`,
      );
    }
    return media;
  }

  private validatePostMedia(post: Post): void {
    const context = `Post "${post.slug}"`;

    this.requireMedia(post.cover, `${context} cover`, "image");

    if (post.hero) {
      this.requireMedia(post.hero, `${context} hero`, "image");
    }

    if (post.video) {
      this.requireMedia(post.video, `${context} video`, "video");
    }
  }

  private validateRelatedPosts(post: Post): void {
    for (const relatedId of post.relatedPosts) {
      const relatedPost = this.postIndex.get(relatedId);

      if (!relatedPost)
        throw new Error(
          `Post "${post.slug}": Related post ${relatedId} does not exist`,
        );

      if (post.status === "published" && relatedPost.status !== "published") {
        throw new Error(
          `Post "${post.slug}": Cannot reference draft post "${relatedPost.slug}"`,
        );
      }
    }
  }

  private validateUniqueSlugs(
    entries: readonly { slug: string }[],
    collectionName: string,
  ): void {
    const slugs = new Set<string>();

    for (const entry of entries) {
      if (slugs.has(entry.slug)) {
        throw new Error(`Duplicate slug in ${collectionName}`);
      }

      slugs.add(entry.slug);
    }
  }

  private validatePosts(): void {
    this.validateUniqueSlugs(this.content.posts, "posts");

    for (const post of this.content.posts) {
      this.validatePostMedia(post);
      this.validateRelatedPosts(post);
      this.validatePublicationState(post);
    }
  }
  private validatePins(): void {
    for (const pin of this.content.pins) {
      const context = `Pin "${pin.id}"`;

      switch (pin.kind) {
        case "image":
          this.requireMedia(pin.mediaId, context, "image");
          break;

        case "video":
          this.requireMedia(pin.mediaId, context, "video");
          break;

        case "link":
        case "embed":
          if (pin.preview?.imageMediaId) {
            this.requireMedia(
              pin.preview.imageMediaId,
              `${context} preview`,
              "image",
            );
          }
          break;

        case "note":
        case "quote":
          break;
      }
    }
  }

  private validateAlbums(): void {
    this.validateUniqueSlugs(this.content.albums, "albums");

    for (const album of this.content.albums) {
      const context = `Album "${album.slug}"`;

      this.requireMedia(album.cover, `${context} cover`, "image");

      for (const mediaId of album.mediaIds) {
        this.requireMedia(mediaId, `${context} member`);
      }
    }
  }

  private validatePublicationState(post: Post): void {
    if (
      post.status === "published" &&
      post.publishedAt.getTime() > Date.now()
    ) {
      throw new Error(
        `Post "${post.slug}": Published post cannot have a future publication date`,
      );
    }
  }
}
