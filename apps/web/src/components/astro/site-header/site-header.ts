class SiteHeaderController {
  private previousScrollY = Math.max(0, window.scrollY);
  private accumulatedDelta = 0;
  private hidden = false;

  private readonly hideThreshold = 12;
  private readonly showThreshold = 6;

  constructor(
    private readonly header: HTMLElement,
    private readonly menu: HTMLButtonElement,
  ) {
    this.bindEvents();
  }

  private bindEvents(): void {
    window.addEventListener("scroll", () => this.handleScroll(), {
      passive: true,
    });

    this.header.addEventListener("focusin", () => {
      this.setHidden(false);
    });
  }

  private handleScroll(): void {
    const currentScrollY = Math.max(0, window.scrollY);
    const delta = currentScrollY - this.previousScrollY;

    this.previousScrollY = currentScrollY;

    if (
      currentScrollY <= this.header.offsetHeight ||
      this.menu.getAttribute("aria-expanded") === "true" ||
      this.header.querySelector(":focus-visible")
    ) {
      this.accumulatedDelta = 0;
      this.setHidden(false);
      return;
    }

    if (Math.sign(delta) !== Math.sign(this.accumulatedDelta)) {
      this.accumulatedDelta = 0;
    }

    this.accumulatedDelta += delta;

    if (this.accumulatedDelta >= this.hideThreshold) {
      this.setHidden(true);
      this.accumulatedDelta = 0;
    } else if (this.accumulatedDelta <= -this.showThreshold) {
      this.setHidden(false);
      this.accumulatedDelta = 0;
    }
  }

  private setHidden(hidden: boolean): void {
    if (this.hidden === hidden) return;

    this.hidden = hidden;
    this.header.dataset.hidden = String(hidden);
  }
}

const header = document.querySelector<HTMLElement>(".site-header");
const menu = header?.querySelector<HTMLButtonElement>(".site-header__menu");

if (header && menu) {
  new SiteHeaderController(header, menu);
}
