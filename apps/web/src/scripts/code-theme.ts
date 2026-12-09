type CodeTheme = "light" | "dark";

class CodeThemeController {
  private readonly buttons: HTMLButtonElement[];

  constructor(private readonly article: HTMLElement) {
    this.buttons = Array.from(
      article.querySelectorAll<HTMLButtonElement>(".code-block__theme"),
    );

    this.initialize();
  }

  private get theme(): CodeTheme {
    return this.article.dataset.codeTheme === "dark" ? "dark" : "light";
  }

  private set theme(value: CodeTheme) {
    this.article.dataset.codeTheme = value;
    this.updateControls();
  }

  private initialize(): void {
    for (const button of this.buttons) {
      button.hidden = false;

      button.addEventListener("click", () => {
        this.theme = this.theme === "dark" ? "light" : "dark";
      });
    }

    this.updateControls();
  }

  private updateControls(): void {
    for (const button of this.buttons){
      button.setAttribute(
        "aria-pressed",
        String(this.theme === "dark")
      );

      button.title =
        this.theme === "dark"
          ? "Switch to light theme"
          : "Switch to dark theme";
    }
  }
}

const article = document.querySelector<HTMLElement>(".post[data-code-theme]");

if (article) {
  new CodeThemeController(article);
}
