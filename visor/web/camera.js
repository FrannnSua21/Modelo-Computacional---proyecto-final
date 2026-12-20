// Órbita ortográfica. El zoom es independiente del ángulo. El pivote está
// en coordenadas del terreno, por lo que no se desplaza al girar tras un zoom.
const limit = (v, a, b) => Math.max(a, Math.min(b, v));
const fresh = () => ({ x: 0, y: 0, turn: 0, tilt: 0.53, zoom: 1 });
export class Camera {
  constructor() {
    this.now = fresh();
    this.goal = fresh();
    this.width = 1;
    this.height = 1;
    this.span = 18;
  }
  resize(w, h, span = this.span) {
    this.width = w;
    this.height = h;
    this.span = span;
    this.base = Math.min((w - 56) / 15.2, (h - 77) / span);
  }
  reset(instant = false) {
    this.goal = fresh();
    if (instant) this.now = fresh();
    else this.now.turn = Math.atan2(Math.sin(this.now.turn), Math.cos(this.now.turn));
  }
  orbit(dx, dy) {
    this.goal.turn += dx * 0.006;
    this.goal.tilt = limit(this.goal.tilt + dy * 0.005, 0, 1.23);
  }
  basis(q = this.now) {
    const c = Math.cos(q.turn),
      s = Math.sin(q.turn),
      a = Math.cos(q.tilt),
      b = Math.sin(q.tilt);
    return [
      [c, -s, 0],
      [s * a, c * a, b],
      [-s * b, -c * b, a],
    ];
  }
  unproject(px, py, q = this.goal) {
    const s = this.base * q.zoom,
      c = Math.cos(q.turn),
      t = Math.sin(q.turn);
    const u = (px - this.width / 2) / s,
      v = (this.height / 2 - py) / (s * Math.cos(q.tilt));
    return [q.x + u * c + v * t, q.y - u * t + v * c];
  }
  pan(dx, dy) {
    const [x, y] = this.unproject(this.width / 2 - dx, this.height / 2 - dy);
    this.goal.x = x;
    this.goal.y = y;
  }
  zoomAt(px, py, factor) {
    const [x, y] = this.unproject(px, py);
    this.goal.zoom = limit(this.goal.zoom * factor, 0.42, 23);
    const [u, v] = this.unproject(px, py);
    this.goal.x += x - u;
    this.goal.y += y - v;
  }
  step(dt) {
    let active = false;
    const f = 1 - Math.exp(-Math.min(50, dt) / 47);
    for (const k in this.goal) {
      const diff = this.goal[k] - this.now[k];
      if (Math.abs(diff) > 1e-5) {
        // El desplazamiento es lineal en unidades del terreno, así que hay que
        // interpolar la escala inversa para que el punto anclado no oscile.
        if (k === 'zoom') this.now.zoom = 1 / ((1 - f) / this.now.zoom + f / this.goal.zoom);
        else this.now[k] += f * diff;
        active = true;
      } else this.now[k] = this.goal[k];
    }
    return active;
  }
}
