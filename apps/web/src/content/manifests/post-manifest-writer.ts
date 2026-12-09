import { mkdir, writeFile } from "node:fs/promises";
import { dirname } from "node:path";

import type { PostManifest } from "./post-manifest";


export class PostManifestWriter {
  constructor(private readonly outputPath: string) {}

  public async write(manifest: PostManifest): Promise<void> {
    await mkdir(dirname(this.outputPath), {
      recursive: true,
    });

    const serialized = JSON.stringify(manifest, null, 2);

    await writeFile(this.outputPath, `${serialized}\n`, "utf8");
  }
}
