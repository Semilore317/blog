export class AdaptiveVideoController {
  public constructor(
    private readonly video: HTMLVideoElement,
    private readonly status: HTMLElement,
    private readonly playlistUrl: string,
  ) {}

  public async load(): Promise<void> {
    try{
      if(
        this.video.canPlayType("application/vnd.apple.mpegurl")
      ){
        this.video.addEventListener(
          "error",
          () => this.fail("Unable to load video."),
          { once: true },
        );

        this.video.src = this.playlistUrl;
        return;
      }

      const { default: Hls } = await import("hls.js");

      if (!Hls.isSupported()){
        this.fail("Adaptive video is unsupported by this browser.");
        return;
      }

      const hls = new Hls({
        maxBufferLength: 8,
        maxMaxBufferLength: 12,
      });

      hls.on(Hls.Events.ERROR, (_, data) => {
        if(data.fatal){
          hls.destroy();
          this.fail("Unable to load video. Reload to entry.");
        }
      });

      hls.loadSource(this.playlistUrl);
      hls.attachMedia(this.video);
    } catch{
      this.fail("Unable to initialize video playback.");
    }
  }

  private fail(message: string): void{
    this.status.textContent = message;
    this.status.hidden = false;
  }
}
