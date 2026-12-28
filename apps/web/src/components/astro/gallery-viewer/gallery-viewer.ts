import { AdaptiveVideoController } from "../technical/video/adaptive-video";
import { ImageInteractionController } from "./image-interaction";

export class GalleryViewerController {
  private readonly stage: HTMLElement;
  private readonly count: HTMLElement;

  private readonly previous: HTMLButtonElement;
  private readonly next: HTMLButtonElement;

  private readonly triggers: HTMLButtonElement[];
  private readonly templates = new Map<string, HTMLTemplateElement>();

  private readonly imageInteraction: ImageInteractionController;

  private activeTriggers: HTMLButtonElement[] = [];
  private activeIndex = 0;

  private opener?: HTMLButtonElement;
  private adaptiveController?: AdaptiveVideoController;

  public constructor(private readonly dialog: HTMLDialogElement) {
    const root = dialog.closest("[data-gallery-root]");

    if (!root) {
      throw new Error("Gallery viewer has no associated gallery");
    }

    this.stage = this.requireElement("[data-viewer-stage]");
    this.count = this.requireElement("[data-viewer-count]");

    this.previous = this.requireElement<HTMLButtonElement>(
      "[data-viewer-previous]",
    );

    this.next = this.requireElement<HTMLButtonElement>(
      "[data-viewer-next]",
    );

    this.triggers = Array.from(
      root.querySelectorAll<HTMLButtonElement>("[data-gallery-media-id]"),
    );

    this.dialog
      .querySelectorAll<HTMLTemplateElement>("[data-viewer-template]")
      .forEach((template) => {
        const id = template.dataset.viewerTemplate;

        if (id) {
          this.templates.set(id, template);
        }
      });

    this.imageInteraction = new ImageInteractionController(
      this.stage,
      this.requireElement("[data-viewer-zoom]"),
      (direction) => this.navigate(direction),
    );

    this.bindEvents();
  }

  private requireElement<T extends HTMLElement = HTMLElement>(
    selector: string,
  ): T {
    const element = this.dialog.querySelector<T>(selector);

    if (!element) {
      throw new Error(`Missing viewer element: ${selector}`);
    }

    return element;
  }

  private bindEvents(): void {
    this.triggers.forEach((trigger) => {
      trigger.addEventListener("click", () => this.open(trigger));
    });

    this.previous.addEventListener("click", () => this.navigate(-1));
    this.next.addEventListener("click", () => this.navigate(1));

    this.dialog.addEventListener("keydown", (event) => {
      if (event.composedPath().some(
        (element) => element instanceof HTMLVideoElement,
      )) {
        return;
      }

      if (event.key === "ArrowLeft") {
        event.preventDefault();
        this.navigate(-1);
      }

      if (event.key === "ArrowRight") {
        event.preventDefault();
        this.navigate(1);
      }
    });

    this.dialog.addEventListener("close", () => {
      this.clearStage();

      this.opener?.focus({ preventScroll: true });
      this.opener = undefined;
    });
  }

  private open(trigger: HTMLButtonElement): void {
    if (this.dialog.open) return;

    this.activeTriggers = this.triggers.filter(
      (item) => !item.closest<HTMLElement>("[data-gallery-kind]")?.hidden,
    );

    this.activeIndex = this.activeTriggers.indexOf(trigger);

    if (this.activeIndex === -1) return;

    this.opener = trigger;

    this.dialog.showModal();
    this.render();
  }

  private navigate(direction: number): void {
    const nextIndex = this.activeIndex + direction;

    if (
      nextIndex < 0 ||
      nextIndex >= this.activeTriggers.length
    ) {
      return;
    }

    this.activeIndex = nextIndex;
    this.render();
  }

  private render(): void {
    this.clearStage();

    const trigger = this.activeTriggers[this.activeIndex];
    const id = trigger?.dataset.galleryMediaId;

    if (!id) return;

    const template = this.templates.get(id);

    if (!template) return;

    this.stage.replaceChildren(
      template.content.cloneNode(true),
    );

    this.stage.querySelectorAll("img").forEach((image) => {
      image.loading = "eager";
    });

    this.imageInteraction.setImage(
      this.stage.querySelector<HTMLImageElement>("img") ?? undefined,
    );

    this.count.textContent =
      `${this.activeIndex + 1} / ${this.activeTriggers.length}`;

    this.previous.setAttribute(
      "aria-disabled",
      String(this.activeIndex === 0),
    );

    this.next.setAttribute(
      "aria-disabled",
      String(this.activeIndex === this.activeTriggers.length - 1),
    );

    const video = this.stage.querySelector<HTMLVideoElement>("video");

    const status = this.stage.querySelector<HTMLElement>(
      "[data-viewer-video-status]",
    );

    if (video && status && video.dataset.viewerPlaylist) {
      this.adaptiveController = new AdaptiveVideoController(
        video,
        status,
        video.dataset.viewerPlaylist,
      );

      void this.adaptiveController.load();
    }
  }

  private clearStage(): void {
    this.imageInteraction.setImage(undefined);
    this.adaptiveController?.destroy();
    this.adaptiveController = undefined;

    this.stage.querySelectorAll("video").forEach((video) => {
      video.pause();
      video.removeAttribute("src");

      video.querySelectorAll("source, track").forEach((element) => {
        element.remove();
      });

      video.load();
    });

    this.stage.replaceChildren();
  }
}
