class TableOfContentsController {
  private readonly links: HTMLAnchorElement[];
  private readonly headings: HTMLElement[];

  constructor(private readonly container: HTMLElement) {
    this.links = Array.from(
      container.querySelectorAll<HTMLAnchorElement>('a[href^="#"]'),
    );

    this.headings = this.links
      .map((link) => document.getElementById(link.hash.slice(1)))
      .filter((heading): heading is HTMLElement => heading !== null);

    this.initializeDisclosure();
    this.bindEvents();
    this.updateActiveSection();
  }

  private bindEvents(): void {
    window.addEventListener("scroll", () => this.updateActiveSection(), {
      passive: true,
    });

    window.addEventListener("resize", () => {
      this.updateActiveSection();
    });
  }

  private updateActiveSection(): void {
    const headerHeight =
      document.querySelector(".site-header")?.clientHeight ?? 0;

    const activationOffset = headerHeight + 48;

    let activeHeading: HTMLElement | undefined;

    for (const heading of this.headings) {
      if (heading.getBoundingClientRect().top > activationOffset) break;

      activeHeading = heading;
    }

    for (const link of this.links) {
      if (link.hash.slice(1) === activeHeading?.id) {
        link.setAttribute("aria-current", "location");
      } else {
        link.removeAttribute("aria-current");
      }
    }
  }
}

const tableOfContents = document.querySelector<HTMLElement>(".table-of-contents");

if(tableOfContents)
  new TableOfContentsController(tableOfContents);
