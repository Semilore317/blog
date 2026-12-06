type NavigationState = "closed" | "opening" | "open" | "closing";

class NavigationController {
  private state: NavigationState = "closed";

  constructor(
    private readonly dialog: HTMLDialogElement,
    private readonly trigger: HTMLButtonElement,
    private readonly closeButton: HTMLButtonElement,
  ) {
    this.bindEvents();
  }

  public async open(): Promise<void>{
    if (this.state !== "closed") {
      return;
    }

    this.updateTransformOrigin();

    this.state = "opening";
    this.dialog.dataset.state = this.state;

    this.dialog.showModal();

    this.trigger.setAttribute("aria-expanded", "true");

    document.documentElement.classList.add("navigation-open");

    await this.waitForAnimation();

    if (this.state === "opening") {
      this.state = "open";
      this.dialog.dataset.state = this.state;
    }
  }

  public async close(): Promise<void> {
    if (this.state === "closed" || this.state === "closing") {
      return;
    }

    this.state = "closing";
    this.dialog.dataset.state = this.state;

    await this.waitForAnimation();

    this.dialog.close();

    this.state = "closed";
    this.dialog.dataset.state = this.state;

    this.trigger.setAttribute("aria-expanded", "false");

    document.documentElement.classList.remove("navigation-open");

    this.trigger.focus({ preventScroll: true });
  }

  private bindEvents(): void {
    this.trigger.addEventListener("click", () => {
      void this.open();
    });

    this.closeButton.addEventListener("click", () => {
      void this.close();
    });

    this.dialog.addEventListener("cancel", (event) => {
      event.preventDefault();
      void this.close();
    });
  }

  private updateTransformOrigin(): void{
    const bounds = this.trigger.getBoundingClientRect();

    const x = bounds.left + bounds.width / 2;
    const y = bounds.top + bounds.height / 2;

    this.dialog.style.setProperty("--navigation-origin-x", `${x}px`);
    this.dialog.style.setProperty("--navigation-origin-y", `${y}px`);
  }

  private async waitForAnimation(): Promise<void>{
    const animations = this.dialog.getAnimations({
      subtree: true,
    });

    await Promise.allSettled(
      animations.map((animation) => animation.finished)
    );
  }
}

const dialog = document.querySelector<HTMLDialogElement>("#navigation-overlay");
const trigger = document.querySelector<HTMLButtonElement>(".site-header__menu");
const closeButton = dialog?.querySelector<HTMLButtonElement>(".navigation-overlay__close");

if (dialog && trigger && closeButton) { 
  new NavigationController(dialog, trigger, closeButton);
}