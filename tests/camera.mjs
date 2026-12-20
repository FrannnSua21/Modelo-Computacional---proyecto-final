import assert from 'node:assert/strict';
import { test } from 'node:test';
import { Camera } from '../visor/web/camera.js';

test('orbitar conserva la distancia y el punto central', () => {
  const c = new Camera();
  c.resize(970, 601);
  c.pan(-120, 54);
  const center = c.unproject(485, 300.5),
    scale = c.base;
  for (let i = 0; i < 300; i++) {
    c.orbit(13, Math.sin(i) * 180);
    c.step(16);
    assert.equal(c.base, scale);
    assert.equal(c.goal.zoom, 1);
    assert.deepEqual(c.unproject(485, 300.5), center);
    assert.ok(c.now.tilt >= 0 && c.now.tilt <= 1.23);
    for (const axis of c.basis()) assert.ok(Math.abs(Math.hypot(...axis) - 1) < 1e-9);
  }
});

test('el zoom mantiene el anclaje durante la transición incluso tras girar', () => {
  for (const dy of [0, -400, 70, 500]) {
    const c = new Camera();
    c.resize(1024, 700);
    c.orbit(235, dy);
    while (c.step(20)) {}
    const before = c.unproject(754, 551);
    c.zoomAt(754, 551, 3.8);
    for (let i = 0; i < 80; i++) {
      c.step(16);
      const [x, y] = c.unproject(754, 551, c.now);
      assert.ok(Math.hypot(x - before[0], y - before[1]) < 0.00003);
    }
  }
});
