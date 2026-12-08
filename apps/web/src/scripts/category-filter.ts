import type { Post } from "../content/schemas/posts";

type CategoryFilter = "all" | Post["category"];

class CategoryFilterController {
  private readonly buttons: HTMLButtonElement[];
  private readonly articles: HTMLElement[];
  private readonly emptyState: HTMLElement | null;

  constructor(private readonly container: HTMLElement) {
    this.buttons = Array.from(
      container.querySelectorAll<HTMLButtonElement>(
        ".writing__filters button[data-category]",
      ),
    );

    this.articles = Array.from(
      container.querySelectorAll<HTMLElement>(".article-preview"),
    );

    this.emptyState = container.querySelector<HTMLElement>(".writing__empty");

    this.bindEvents();
    this.restoreFromUrl();
  }

  private applyFilter(category: CategoryFilter): void {
    let visibleCount = 0;

    for (const article of this.articles) {
      article.hidden =
        category !== "all" && article.dataset.category !== category;

      if (!article.hidden) {
        visibleCount++;
      }
    }

    for (const button of this.buttons) {
      button.setAttribute(
        "aria-pressed",
        String(button.dataset.category === category),
      );
    }

    if (this.emptyState) {
      this.emptyState.textContent =
        this.articles.length === 0
          ? "No published posts yet."
          : "No posts in this category yet.";

      this.emptyState.hidden = visibleCount !== 0;
    }
  }

  private isCategoryFilter(value: unknown): value is CategoryFilter {
    return value === "all" || value === "engineering" || value === "personal";
  }

  private restoreFromUrl(): void {
    const url = new URL(window.location.href);
    const category = url.searchParams.get("category");

    this.applyFilter(this.isCategoryFilter(category) ? category : "all");
  }

  private updateUrl(category: CategoryFilter): void {
    const url = new URL(window.location.href);

    if (category === "all") url.searchParams.delete("category");
    else url.searchParams.set("category", category);

    if (url.href !== window.location.href)
      window.history.pushState(null, "", url);
  }

  private bindEvents(): void {
    for (const button of this.buttons) {
      button.addEventListener("click", () => {
        const category = button.dataset.category;

        if (!this.isCategoryFilter(category)) return;

        this.applyFilter(category);
        this.updateUrl(category);
      });
    }

    window.addEventListener("popstate", () => {
      this.restoreFromUrl();
    });
  }
}

const writing = document.querySelector<HTMLElement>(".writing");

if (writing) {
  new CategoryFilterController(writing);
}
