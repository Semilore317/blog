import { LitElement, html } from "lit";

export class DemoCounter extends LitElement {
  static override properties = {
    count: { state: true },
  };

  declare private count: number;

  constructor() {
    super();
    this.count = 0;
  }

  private increment(): void {
    this.count++;
  }

  protected override render() {
    return html`
      <button type="button" @click=${this.increment}>
        Count: ${this.count}
      </button>
    `;
  }
}

customElements.define("blog-demo-counter", DemoCounter);
