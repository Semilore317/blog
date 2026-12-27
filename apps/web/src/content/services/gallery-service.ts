import { getCollection } from "astro:content";

import type { Album } from "../schemas/album";
import type { Media } from "../schemas/media";
import type { MediaService } from "./media-service";

type Image = Extract<Media, { type: "image" }>;

export type GalleryItem =
  | {
      kind: "media";
      media: Media;
    }
  | {
      kind: "album";
      album: Album;
      cover: Image;
    };

export class GalleryService {
  private constructor(
    private readonly mediaService: MediaService,
    private readonly albums: readonly Album[],
  ) {}

  public static async create(
    mediaService: MediaService,
  ): Promise<GalleryService> {
    const entries = await getCollection("albums");

    return new GalleryService(
      mediaService,
      entries.map((entry) => entry.data),
    );
  }

  public getAlbums(): readonly Album[] {
    return this.albums;
  }

  public getAllItems(): readonly GalleryItem[] {
    const albumMediaIds = new Set(
      this.albums.flatMap((album) => album.mediaIds),
    );

    const standaloneItems: GalleryItem[] = this.mediaService
      .getGalleryMedia()
      .filter((media) => !albumMediaIds.has(media.id))
      .map((media) => ({
        kind: "media",
        media,
      }));

    const albumItems: GalleryItem[] = this.albums.map((album) => ({
      kind: "album",
      album,
      cover: this.mediaService.getImageById(album.cover),
    }));

    return [...standaloneItems, ...albumItems].sort(
      (a, b) =>
        this.getTimestamp(b) - this.getTimestamp(a) ||
        this.getId(a).localeCompare(this.getId(b)),
    );
  }

  public getAlbumItems(album: Album): readonly GalleryItem[] {
    return album.mediaIds.map((id) => ({
      kind: "media",
      media: this.mediaService.getById(id),
    }));
  }

  private getTimestamp(item: GalleryItem): number {
    return item.kind === "album"
      ? item.album.date?.getTime() ?? 0
      : item.media.captureDate?.getTime() ?? 0;
  }

  private getId(item: GalleryItem): string {
    return item.kind === "album"
      ? item.album.id
      : item.media.id;
  }
}
