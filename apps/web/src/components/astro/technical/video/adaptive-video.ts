import type Hls from "hls.js";

export class AdaptiveVideoController {
  private hls?: Hls;
  private disposed = false;

  private readonly onNativeError = (): void => {
    this.fail("Unable to load video.");
  };

  public constructor(
    private readonly video: HTMLVideoElement,
    private readonly status: HTMLElement,
    private readonly playlistUrl: string,
  ) {}

  public async load(): Promise<void> {
    if (this.disposed) return;

    try {
      if (this.video.canPlayType("application/vnd.apple.mpegurl")) {
        this.video.addEventListener(
          "error",
          this.onNativeError,
          { once: true },
        );

        this.video.src = this.playlistUrl;
        return;
      }

      const { default: Hls } = await import("hls.js");

      if (this.disposed) return;

      if (!Hls.isSupported()) {
        this.fail("Adaptive video is unsupported by this browser.");
        return;
      }

      const hls = new Hls({
        maxBufferLength: 8,
        maxMaxBufferLength: 12,
      });

      this.hls = hls;

      hls.on(Hls.Events.ERROR, (_, data) => {
        if (data.fatal && !this.disposed) {
          hls.destroy();
          this.hls = undefined;

          this.fail("Unable to load video.");
        }
      });

      hls.loadSource(this.playlistUrl);
      hls.attachMedia(this.video);
    } catch {
      if (!this.disposed) {
        this.fail("Unable to initialize video playback.");
      }
    }
  }

  public destroy(): void {
    if (this.disposed) return;

    this.disposed = true;

    this.video.removeEventListener(
      "error",
      this.onNativeError,
    );

    this.video.pause();

    this.hls?.destroy();
    this.hls = undefined;

    this.video.removeAttribute("src");
    this.video.load();
  }

  private fail(message: string): void {
    this.status.textContent = message;
    this.status.hidden = false;
  }
}
