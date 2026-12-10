import { LitElement, html, unsafeCSS } from "lit";

import styles from "./cache-latency.scss?inline";

export class CacheLatency extends LitElement {
  static override styles = unsafeCSS(styles);
  // properties lit is observing for changes
  static override properties = {
    hitRate: { state: true },
  };

  declare private hitRate: number;

  private readonly cacheLatency = 0.1;
  private readonly diskLatency = 10;

  constructor() {
    super();

    this.hitRate = 80;
  }

  private get expectedLatency(): number {
    const probability = this.hitRate / 100;

    return (
      probability * this.cacheLatency + (1 - probability) * this.diskLatency
    );
  }

  private handleInput(event: Event): void {
    const input = event.target as HTMLInputElement;

    this.hitRate = input.valueAsNumber;
  }

  protected override render() {
    return html`
      <div class="simulator">
        <div class="parameters">
          <span>Cache latency: ${this.cacheLatency} ms</span>
          <span>Disk latency: ${this.diskLatency} ms</span>
        </div>

        <div class="control">
          <label for="hit-rate">Cache hit rate</label>
          <output for="hit-rate">${this.hitRate}%</output>

          <input
            id="hit-rate"
            type="range"
            min="0"
            max="100"
            step="1"
            .value=${String(this.hitRate)}
            @input=${this.handleInput}
          />
        </div>

        <div class="distribution" aria-hidden="true">
          <div
            class="distribution__hits"
            style=${`width: ${this.hitRate}%`}
          ></div>
        </div>

        <div class="parameters">
          <span>Hits: ${this.hitRate}%</span>
          <span>Misses: ${100 - this.hitRate}%</span>
        </div>

        <div class="result" aria-live="polite">
          <span>Expected access latency</span>

          <strong>${this.expectedLatency.toFixed(2)} ms</strong>
        </div>
      </div>
    `;
  }
}

customElements.define("cache-latency", CacheLatency);
