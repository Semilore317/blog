import { getCollection } from "astro:content";
import type { Pin } from "../schemas/pin";

export class PinService {
  private constructor(private readonly pins: readonly Pin[]) {}

  public static async create(): Promise<PinService> {
    const entries = await getCollection("pins");

    return new PinService(entries.map((entry) => entry.data));
  }

  public getAllPins(): readonly Pin[] {
    return [...this.pins].sort(
      (a, b) =>
        (b.date?.getTime() ?? 0) - (a.date?.getTime() ?? 0) ||
        a.id.localeCompare(b.id),
    );
  }
}
