import { getCollection } from "astro:content";
import type { Media } from "../schemas/media";
import { IdentityIndex } from "../validation/identity-index";

export class MediaService {
  private readonly index: IdentityIndex<Media>;

  private constructor(private readonly media: readonly Media[]) {
    this.index = new IdentityIndex(media, "media");
  }

  public getGalleryMedia(): readonly Media[]{
    return this.media.filter((media) => media.galleryVisible);
  }

  public static async create(): Promise<MediaService> {
    const entries = await getCollection("media");

    return new MediaService(entries.map((entry) => entry.data));
  }

  public getById(id: string): Media {
    const media = this.index.get(id);

    if (!media) throw new Error(`Media ${id} does not exist`);

    return media;
  }

  public getImageById(id: string): Extract<Media, { type: "image" }> {
    const media = this.getById(id);

    if (media.type !== "image") {
      throw new Error(`Media ${id} is not an image`);
    }

    return media;
  }

  public getVideoById(id: string): Extract<Media, {type: "video"}>{
    const media = this.getById(id);

    if(media.type !== "video")
      throw new Error(`Media ${id} is not a video`);

    return media;
  }
}
