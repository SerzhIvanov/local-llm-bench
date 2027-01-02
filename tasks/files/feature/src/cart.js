import { catalog } from './catalog.js';

export class Cart {
  #items = new Map();
  add(sku, qty = 1) {
    if (!catalog[sku]) throw new Error(`Unknown sku: ${sku}`);
    if (!Number.isInteger(qty) || qty < 1) throw new Error('Bad qty');
    this.#items.set(sku, (this.#items.get(sku) ?? 0) + qty);
    return this;
  }
  lines() {
    return [...this.#items].map(([sku, qty]) => ({ sku, qty, sum: catalog[sku].price * qty }));
  }
  total() {
    return this.lines().reduce((s, l) => s + l.sum, 0);
  }
}
