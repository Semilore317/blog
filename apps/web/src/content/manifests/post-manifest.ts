import { createHash } from "node:crypto";

import type { Post } from "../schemas/posts";

const POST_MANIFEST_SCHEMA_VERSION = 1 as const;

export type PostManifestEntry = Pick<Post, "id" | "slug" | "title" | "status">;

export interface PostManifest {
  schemaVersion: typeof POST_MANIFEST_SCHEMA_VERSION;
  manifestVersion: string;
  posts: PostManifestEntry[];
}

export class PostManifestBuilder {
  constructor(private readonly posts: readonly Post[]) {}

  public build(): PostManifest{
    const entries = this.getEntries();

    return{
      schemaVersion: 1,
      manifestVersion: this.generateVersion(entries),
      posts: entries,
    }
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

  private generateVersion(
    entries: readonly PostManifestEntry[],
  ): string{
    const payload = JSON.stringify({
      schemaVersion: 1,
      posts: entries,
    });

    const hash = createHash("sha256")
      .update(payload, "utf-8")
      .digest("hex");

      return `sha256:${hash}`;
  }
}
