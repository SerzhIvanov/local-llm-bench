import test from 'node:test';
import assert from 'node:assert/strict';
import { Cart } from '../src/cart.js';

test('total', () => {
  assert.equal(new Cart().add('tea', 2).total(), 90000);
});
