interface Gesture {
  pointerId: number;
  startX: number;
  startY: number;
  originX: number;
  originY: number;
  panning: boolean;
  touch: boolean;
}

export class ImageInteractionController {
  private static readonly MIN_ZOOM = 1;
  private static readonly MAX_ZOOM = 3;
  private static readonly ZOOM_STEP = 0.25;
  private static readonly SWIPE_THRESHOLD = 60;

  private image?: HTMLImageElement;
  private gesture?: Gesture;

  private scale = 1;
  private offsetX = 0;
  private offsetY = 0;

  private readonly zoomIn: HTMLButtonElement;
  private readonly zoomOut: HTMLButtonElement;
  private readonly zoomReset: HTMLButtonElement;

  public constructor(
    private readonly stage: HTMLElement,
    private readonly controls: HTMLElement,
    private readonly navigate: (direction: number) => void,
  ) {
    this.zoomIn = this.requireButton("[data-viewer-zoom-in]");
    this.zoomOut = this.requireButton("[data-viewer-zoom-out]");
    this.zoomReset = this.requireButton("[data-viewer-zoom-reset]");

    this.bindEvents();
  }

  private requireButton(selector: string): HTMLButtonElement {
    const button =
      this.controls.querySelector<HTMLButtonElement>(selector);

    if (!button) {
      throw new Error(`Missing zoom control: ${selector}`);
    }

    return button;
  }

  public setImage(image?: HTMLImageElement): void {
    this.endGesture();

    if (this.image) {
      this.image.style.removeProperty("transform");
    }

    this.image = image;

    this.scale = 1;
    this.offsetX = 0;
    this.offsetY = 0;

    this.controls.hidden = !image;

    if (image) {
      image.draggable = false;
    }

    this.render();
  }

  private bindEvents(): void {
    this.zoomIn.addEventListener("click", () => {
      this.setScale(
        this.scale + ImageInteractionController.ZOOM_STEP,
      );
    });

    this.zoomOut.addEventListener("click", () => {
      this.setScale(
        this.scale - ImageInteractionController.ZOOM_STEP,
      );
    });

    this.zoomReset.addEventListener("click", () => {
      this.setScale(1);
    });

    this.stage.addEventListener(
      "wheel",
      (event) => {
        if (!this.image || event.ctrlKey) return;

        if (!this.isImageTarget(event.target)) return;

        event.preventDefault();

        this.setScale(
          this.scale -
            Math.sign(event.deltaY) *
              ImageInteractionController.ZOOM_STEP,
        );
      },
      { passive: false },
    );

    this.stage.addEventListener("dblclick", (event) => {
      if (!this.image || !this.isImageTarget(event.target)) return;

      this.setScale(this.scale > 1 ? 1 : 2);
    });

    this.stage.addEventListener("pointerdown", (event) => {
      this.startGesture(event);
    });

    this.stage.addEventListener("pointermove", (event) => {
      this.moveGesture(event);
    });

    this.stage.addEventListener("pointerup", (event) => {
      this.completeGesture(event);
    });

    this.stage.addEventListener("pointercancel", () => {
      this.endGesture();
    });

    this.stage.addEventListener("lostpointercapture", () => {
      this.gesture = undefined;
    });

    window.addEventListener("resize", () => {
      this.render();
    });
  }

  private isImageTarget(target: EventTarget | null): boolean {
    return (
      target instanceof Element &&
      Boolean(target.closest("[data-viewer-image]"))
    );
  }

  private setScale(value: number): void {
    if (!this.image) return;

    this.scale = Math.min(
      ImageInteractionController.MAX_ZOOM,
      Math.max(ImageInteractionController.MIN_ZOOM, value),
    );

    if (this.scale === 1) {
      this.offsetX = 0;
      this.offsetY = 0;
    }

    this.render();
  }

  private startGesture(event: PointerEvent): void {
    if (
      !this.image ||
      !event.isPrimary ||
      !this.isImageTarget(event.target)
    ) {
      return;
    }

    if (event.pointerType === "mouse" && event.button !== 0) {
      return;
    }

    const panning = this.scale > 1;
    const touch = event.pointerType === "touch";

    if (!panning && !touch) return;

    this.gesture = {
      pointerId: event.pointerId,
      startX: event.clientX,
      startY: event.clientY,
      originX: this.offsetX,
      originY: this.offsetY,
      panning,
      touch,
    };

    this.stage.setPointerCapture(event.pointerId);
  }

  private moveGesture(event: PointerEvent): void {
    const gesture = this.gesture;

    if (
      !gesture ||
      gesture.pointerId !== event.pointerId ||
      !gesture.panning
    ) {
      return;
    }

    this.offsetX =
      gesture.originX + event.clientX - gesture.startX;

    this.offsetY =
      gesture.originY + event.clientY - gesture.startY;

    this.render();
  }

  private completeGesture(event: PointerEvent): void {
    const gesture = this.gesture;

    if (!gesture || gesture.pointerId !== event.pointerId) {
      return;
    }

    const deltaX = event.clientX - gesture.startX;
    const deltaY = event.clientY - gesture.startY;

    const shouldSwipe =
      gesture.touch &&
      !gesture.panning &&
      Math.abs(deltaX) >= ImageInteractionController.SWIPE_THRESHOLD &&
      Math.abs(deltaX) > Math.abs(deltaY) * 1.25;

    this.endGesture();

    if (shouldSwipe) {
      this.navigate(deltaX < 0 ? 1 : -1);
    }
  }

  private endGesture(): void {
    const pointerId = this.gesture?.pointerId;

    this.gesture = undefined;

    if (
      pointerId !== undefined &&
      this.stage.hasPointerCapture(pointerId)
    ) {
      this.stage.releasePointerCapture(pointerId);
    }
  }

  private constrainOffsets(): void {
    const image = this.image;

    if (!image || !image.naturalWidth || !image.naturalHeight) {
      this.offsetX = 0;
      this.offsetY = 0;
      return;
    }

    const width = image.clientWidth;
    const height = image.clientHeight;

    const fit = Math.min(
      width / image.naturalWidth,
      height / image.naturalHeight,
    );

    const renderedWidth = image.naturalWidth * fit;
    const renderedHeight = image.naturalHeight * fit;

    const maxX = Math.max(
      0,
      (renderedWidth * this.scale - width) / 2,
    );

    const maxY = Math.max(
      0,
      (renderedHeight * this.scale - height) / 2,
    );

    this.offsetX = Math.max(
      -maxX,
      Math.min(maxX, this.offsetX),
    );

    this.offsetY = Math.max(
      -maxY,
      Math.min(maxY, this.offsetY),
    );
  }

  private render(): void {
    this.constrainOffsets();

    if (this.image) {
      this.image.style.transform =
        `translate(${this.offsetX}px, ${this.offsetY}px) ` +
        `scale(${this.scale})`;

      const container = this.image.closest<HTMLElement>(
        "[data-viewer-image]",
      );

      if (container) {
        container.dataset.zoomed = String(this.scale > 1);
      }
    }

    this.zoomReset.textContent =
      `${Math.round(this.scale * 100)}%`;

    this.zoomIn.disabled =
      this.scale >= ImageInteractionController.MAX_ZOOM;

    this.zoomOut.disabled =
      this.scale <= ImageInteractionController.MIN_ZOOM;
  }
}
