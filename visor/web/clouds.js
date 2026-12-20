// Capa WebGL transparente. La animación se desacopla de la malla de relieve
// para que el movimiento del vapor no obligue a recalcular todo el mapa.
const vertex = `#version 300 es
layout(location=0) in vec3 pos;
layout(location=1) in float temp;
uniform mat3 basis;
uniform vec2 scale,pivot;
uniform float relief,t,pixels,blend;
layout(location=2) in float previous;
out vec3 tint;
out vec3 state;
float rand(vec2 p){return fract(sin(dot(p,vec2(17.543,57.721)))*4444.87);}
void main(){
  float value=mix(previous,temp,blend);
  float heat=smoothstep(7.,29.,value);
  float seed=rand(pos.xy);
  float age=fract(t*(.069+.036*heat+.043*seed)+seed*27.);
  float lift=(.12+age*(.57+heat*.63));
  vec3 center=vec3(pos.xy,pos.z*relief+lift);
  center.x+=.15*sin(seed*19.+age*5.2)+age*.17;
  center.y+=.12*sin(seed*13.+age*3.8);
  vec3 view=basis*(center-vec3(pivot,0.));
  gl_Position=vec4(view.xy*scale,0.,1.);
  gl_PointSize=clamp(pixels*(1.10+.57*seed+.65*age),5.,250.);
  // Frío intenso, frío, templado, cálido, calor intenso.
  tint=mix(vec3(.39,.48,.76),vec3(.60,.77,.91),smoothstep(-3.,9.,value));
  tint=mix(tint,vec3(.94,.84,.66),smoothstep(9.,16.,value));
  tint=mix(tint,vec3(.94,.60,.32),smoothstep(16.,24.,value));
  tint=mix(tint,vec3(.83,.32,.24),smoothstep(24.,33.,value));
  state=vec3(seed,heat,sin(age*3.14159)*(.75+.25*abs(heat*2.-1.)));
}`;
const fragment = `#version 300 es
precision highp float;
in vec3 tint;
in vec3 state;
uniform float t,density;
uniform sampler2D noiseMap;
out vec4 color;
float noise(vec2 p){ return texture(noiseMap,p/128.).r; }
void main(){
  vec2 p=gl_PointCoord*2.-1.;
  if(dot(p,p)>1.)discard;
  float seed=state.x;
  vec2 q=p*vec2(1.05,1.26-state.y*.23)+seed*119.+vec2(-.17*t,.26*t);
  vec2 warp=vec2(noise(q*.92+seed),noise(q*1.28+.11*t))-.5;
  vec2 f=q+warp*.95;
  float n=.5*noise(f*2.)+.28*noise(f*4.1+vec2(0.,t*.28))+
          .15*noise(f*8.5-.16*t)+.07*noise(f*17.);
  vec2 d=p+warp*.26;
  float profile=1.-smoothstep(.07,.94,length(d*vec2(.98,1.12-state.y*.13)));
  float cloud=smoothstep(.12,.79,n*1.13+profile*.32-.22);
  float a=profile*cloud*state.z*density*(1.-smoothstep(.85,1.,length(p)));
  vec3 shade=tint*(.76+.31*n-.14*p.y)+vec3(.045)*cloud;
  color=vec4(shade,a);
}`;

export class Clouds {
  constructor(canvas, program) {
    this.canvas = canvas;
    this.enabled = true;
    this.density = 0.68;
    this.moving = !matchMedia('(prefers-reduced-motion: reduce)').matches;
    const gl = (this.gl = canvas.getContext('webgl2', { alpha: true, antialias: false, depth: false }));
    if (!gl) {
      canvas.hidden = true;
      return;
    }
    this.shader = program(gl, vertex, fragment);
    this.buffer = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, this.buffer);
    for (const [i, n, o] of [
      [0, 3, 0],
      [1, 1, 12],
      [2, 1, 16],
    ]) {
      gl.enableVertexAttribArray(i);
      gl.vertexAttribPointer(i, n, gl.FLOAT, false, 20, o);
    }
    let seed = 7;
    const noise = Uint8Array.from(
      { length: 128 * 128 },
      () => (seed = Math.imul(1664525, seed) + 1013904223) >>> 24,
    );
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R8, 128, 128, 0, gl.RED, gl.UNSIGNED_BYTE, noise);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.enable(gl.BLEND);
    gl.blendFuncSeparate(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA, gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    this.elapsed = 0;
    this.last = 0;
    this.tick = (now) => {
      this.raf = 0;
      if (!this.visible || !this.moving) return;
      if (now - this.last >= 32) this.draw(now);
      this.raf = requestAnimationFrame(this.tick);
    };
    canvas.onwebglcontextrestored = () => location.reload();
  }
  mesh(map) {
    if (!this.gl) return;
    // Una muestra por celda. Se evita concentrar el vapor en zonas de malla densa.
    const taken = new Set(),
      ids = [],
      v = map.vertices;
    const urban = map.scope === 'city',
      size = urban ? 0.54 : 0.61;
    for (let k = 0; k < v.length; k += 8) {
      if (urban && v[k + 6] !== 1) continue;
      const key = Math.floor(v[k] / size) * 1024 + Math.floor(v[k + 1] / size);
      if (taken.has(key)) continue;
      taken.add(key);
      ids.push(k / 8);
    }
    this.ids = ids;
    this.points = new Float32Array(ids.length * 5);
    ids.forEach((id, j) => this.points.set(v.subarray(id * 8, id * 8 + 3), j * 5));
    this.first = true;
  }
  update(fields, duration) {
    if (!this.gl) return;
    const p = this.points;
    this.ids.forEach((id, j) => {
      const x = j * 5 + 3;
      p[x + 1] = p[x];
      p[x] = fields[2 * id] / 100;
    });
    this.fade = this.first || !this.moving ? 0 : duration;
    this.first = false;
    this.start = performance.now();
    const g = this.gl;
    g.bufferData(g.ARRAY_BUFFER, p, g.DYNAMIC_DRAW);
  }
  sync(map) {
    if (!this.gl) return;
    const c = this.canvas;
    this.visible = this.enabled && map.layer === 0 && this.density > 0;
    c.hidden = !this.visible;
    if (!this.visible) return;
    if (c.width !== map.canvas.width || c.height !== map.canvas.height) {
      c.width = map.canvas.width;
      c.height = map.canvas.height;
      this.gl.viewport(0, 0, c.width, c.height);
    }
    this.map = map;
    this.draw(performance.now());
    if (!this.raf && this.moving) this.raf = requestAnimationFrame(this.tick);
  }
  draw(now) {
    const map = this.map,
      g = this.gl,
      p = this.shader,
      cam = map.camera,
      q = cam.now;
    const s = cam.base * q.zoom,
      [a, b, c] = map.basis;
    if (this.moving) this.elapsed += Math.max(0, Math.min(60, now - this.last)) * 0.001;
    this.last = now;
    g.clear(g.COLOR_BUFFER_BIT);
    p.use();
    p.set('basis', 'Matrix3fv', false, [a[0], b[0], c[0], a[1], b[1], c[1], a[2], b[2], c[2]]);
    p.set('scale', '2f', (s * 2) / cam.width, (s * 2) / cam.height);
    p.set('pivot', '2f', q.x, q.y);
    p.set('pixels', '1f', (s * this.canvas.width) / cam.width);
    p.set('relief', '1f', map.relief);
    p.set('t', '1f', this.elapsed);
    p.set('density', '1f', this.density);
    p.set(
      'blend',
      '1f',
      this.fade && this.moving ? Math.min(1, Math.max(0, (now - this.start) / this.fade)) : 1,
    );
    g.drawArrays(g.POINTS, 0, this.ids.length);
  }
}
