export class MediaUrlResolver {
  private static readonly BASE_URL = "https://media.abrahambankole.dev";

  public static resolve(path: string): string {
    if (path.startsWith("/fixtures/")) {
      return path;
    }

    if (path.startsWith("media/")) {
      return `${this.BASE_URL}/${path}`;
    }

    throw new Error(`Unsupported media asset path: ${path}`);
  }
}
