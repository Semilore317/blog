class CodeBlockController {
  private readonly code: HTMLElement | null;
  private readonly copyButton: HTMLButtonElement | null;
  private feedbackTimeout?: number;

  constructor(container: HTMLElement) {
    this.code = container.querySelector("pre code");

    this.copyButton =
      container.querySelector<HTMLButtonElement>(".code-block__copy");

    this.initialize();
  }

  private initialize(): void{
    if(!this.code || !this.copyButton) return;
    if(!navigator.clipboard?.writeText) return;

    this.copyButton.hidden = false;
    this.copyButton.addEventListener("click", () => {
      void this.copy();
    })
  }

  private async copy(): Promise<void>{
    if(!this.code || !this.copyButton) return;

    try{
      await navigator.clipboard.writeText(
        this.code.textContent ?? "",
      );

      this.showFeedback("Copied!");
    } catch {
      this.showFeedback("Copy failed");
    }
  }

  private showFeedback(message: string): void{
    const button = this.copyButton;

    if(!button) return;

    window.clearTimeout(this.feedbackTimeout);

    button.dataset.state
      = message === "Copied!"
          ? "success"
          : "error";

    button.setAttribute("aria-label", message);
    button.title = message;

    this.feedbackTimeout = window.setTimeout(() => {
      delete button.dataset.state;

        button.setAttribute("aria-label", "Copy code");
        button.title = "Copy code";
    }, 2000);
  }
}

document
  .querySelectorAll<HTMLElement>(".code-block")
  .forEach((container) => {
    new CodeBlockController(container);
  })
