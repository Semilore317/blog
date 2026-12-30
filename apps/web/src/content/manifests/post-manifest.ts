import { createHash } from "node:crypto";

import type { Post } from "../schemas/posts";

const POST_MANIFEST_SCHEMA_VERSION = 1 as const;

export type PostManifestEntry = Pick<Post, "id" | "slug" | "title" | "status">;

export interface PostManifest {
  schemaVersion: typeof POST_MANIFEST_SCHEMA_VERSION;
  releaseNumber: number;
  manifestVersion: string;
  posts: PostManifestEntry[];
}

export class PostManifestBuilder {
  constructor(private readonly posts: readonly Post[]) {}

  public build(releaseNumber: number): PostManifest {
    if (!Number.isSafeInteger(releaseNumber) || releaseNumber < 1)
      throw new Error("Release number must be a positive safe integer");

    const entries = this.getEntries();

    return {
      schemaVersion: POST_MANIFEST_SCHEMA_VERSION,
      releaseNumber,
      manifestVersion: this.generateVersion(entries),
      posts: entries,
    };
  }

  private getEntries(): PostManifestEntry[] {
    return this.posts
      .map(({ id, slug, title, status }) => ({
        id,
        slug,
        title,
        status,
      }))
      .sort((first, second) => {
        if (first.id < second.id) return -1;
        if (first.id > second.id) return 1;

        return 0;
      });
  }

  private generateVersion(entries: readonly PostManifestEntry[]): string {
    const payload = JSON.stringify({
      schemaVersion: POST_MANIFEST_SCHEMA_VERSION,
      posts: entries,
    });

    const hash = createHash("sha256").update(payload, "utf-8").digest("hex");

    return `sha256:${hash}`;
  }
}
