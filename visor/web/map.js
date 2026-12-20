import { Camera } from './camera.js';
import { Clouds } from './clouds.js';

export const scales = [
  ['#505883', '#667fa7', '#9bb3c9', '#e1d3b1', '#d8a065', '#bd6646', '#8f3840'],
  ['#415580', '#617fa8', '#a7bccc', '#d9d3c3', '#d4a678', '#b9654d', '#8d3940'],
  ['#736950', '#9c916e', '#c5b086', '#ae855e', '#895f48', '#ac9791', '#ece7db'],
];
export const stops = [
  [-6, 1, 8, 15, 22, 29, 36],
  [-6, -4, -2, 0, 2, 4, 6],
  [0, 1, 2, 3, 4, 5, 6],
];
const VERT = `#version 300 es
layout(location=0) in vec3 pos;
layout(location=1) in vec4 details;
layout(location=2) in vec2 field;
layout(location=3) in vec2 previous;
uniform float blend;
uniform mat3 basis;
uniform vec2 scale, pivot;
uniform float relief;
out vec4 info;
out vec2 values;
out vec3 world;
void main(){
  world=vec3(pos.xy,pos.z*relief);
  vec3 p=basis*(world-vec3(pivot,0.));
  gl_Position=vec4(p.xy*scale,-p.z*.023,1.);
  info=details; values=mix(previous,field,blend)*.01;
}`;
const FRAG = `#version 300 es
precision highp float;
in vec4 info;
in vec2 values;
in vec3 world;
uniform vec3 palette[7];
uniform int layer;
uniform bool city,borders,side,isolines,vapor;
uniform float diffRange;
out vec4 color;
void main(){
  float height=info.x;
  float v=layer==0?(values.x+6.)/7.:(layer==1?values.y*3./diffRange+3.:height/1000.);
  float k=clamp(v,0.,6.);
  int i=min(5,int(k));
  vec3 base=mix(palette[i],palette[i+1],k-float(i));
  float light=clamp(info.y,.54,1.21);
  vec3 n=normalize(cross(dFdx(world),dFdy(world)));
  float shade=mix(light,clamp(.88+.29*dot(n,normalize(vec3(-.55,.75,.65))),.68,1.13),.25);
  if(city && layer!=2){
    vec3 land=mix(vec3(.27,.257,.233),vec3(.16,.22,.29),smoothstep(.15,.65,-info.w));
    base=mix(land,base,smoothstep(.1,.63,info.w));
  }
  float val=layer==0?values.x:(layer==1?values.y:height);
  float interval=layer==0?5.:(layer==1?diffRange/3.:1000.);
  float f=val/interval;
  float spread=max(.00001,fwidth(f));
  float edge=abs(fract(f+.5)-.5);
  float line=1.-smoothstep(0.,spread*.92,edge);
  if(isolines && (!city || layer==2)) base=mix(base,vec3(.14,.13,.12),line*.36*(1.-smoothstep(.16,.66,spread)));
  if(borders) base=mix(base,vec3(.12,.10,.095),info.z*.61);
  if(vapor && layer==0) base*=.78;
  if(side) base=mix(vec3(.135,.127,.117),base*.58,smoothstep(-.25,.26,world.z));
  color=vec4(base*shade,1.);
}`;
const BACK = `#version 300 es
out vec2 uv;
void main(){
  uv=vec2(gl_VertexID==1?3.:-1.,gl_VertexID==2?3.:-1.);
  gl_Position=vec4(uv,0.,1.);
}`;
const PAPER = `#version 300 es
precision highp float;
in vec2 uv;
out vec4 color;
uniform mat3 basis;
uniform vec2 scale,pivot;
uniform sampler2D terrain;
uniform bool country;
void main(){
  vec2 q=uv/scale;
  vec2 xy=pivot+vec2(basis[0].x*q.x-basis[1].x*q.y/basis[2].z,basis[1].x*q.x+basis[0].x*q.y/basis[2].z);
  vec2 geo=vec2(xy.x/.985-75.,clamp(xy.y-9.4,-82.,82.));
  vec2 t=vec2((geo.x+180.)/360.*64.-15.,5.+asinh(tan(radians(geo.y)))*10.185916)/7.;
  vec2 data=texture(terrain,t).rg;
  vec2 border=min(t,1.-t);
  float fade=smoothstep(0.,.095,min(border.x,border.y));
  vec3 sea=mix(vec3(.063,.073,.086),vec3(.105,.121,.145),data.x*2.);
  vec3 land=vec3(.152,.15,.145)+(data.x-.51)*.10;
  vec3 base=mix(sea,land,smoothstep(.49,.51,data.x))*(.64+.71*data.y);
  base=mix(vec3(.073,.076,.082),base,country?fade:0.);
  vec2 coord=country?geo/2.:xy/1.5;
  vec2 grid=abs(fract(coord+.5)-.5)/max(fwidth(coord),vec2(.0001));
  base+=.038*(1.-smoothstep(0.,1.,min(grid.x,grid.y)));
  color=vec4(base*(1.-.22*dot(uv,uv)),1.);
}`;
function program(gl, source, fragment) {
  const p = gl.createProgram();
  for (const [type, src] of [
    [gl.VERTEX_SHADER, source],
    [gl.FRAGMENT_SHADER, fragment],
  ]) {
    const s = gl.createShader(type);
    gl.shaderSource(s, src);
    gl.compileShader(s);
    if (!gl.getShaderParameter(s, gl.COMPILE_STATUS)) throw Error(gl.getShaderInfoLog(s));
    gl.attachShader(p, s);
    gl.deleteShader(s);
  }
  gl.linkProgram(p);
  if (!gl.getProgramParameter(p, gl.LINK_STATUS)) throw Error(gl.getProgramInfoLog(p));
  const locations = {};
  return {
    use() {
      gl.useProgram(p);
    },
    set(key, type, ...args) {
      const loc = (locations[key] ??= gl.getUniformLocation(p, key));
      gl['uniform' + type](loc, ...args);
    },
  };
}
export function unpack(buf) {
  const size = new DataView(buf).getUint32(0, true);
  const info = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, size)));
  let pos = 4 + size;
  function take(Type, n) {
    const arr = new Type(buf, pos, n);
    pos += n * 4;
    return arr;
  }
  const vertices = take(Float32Array, info.vertices * 8);
  const indices = take(Uint32Array, info.indices);
  const edge = take(Uint32Array, info.edges);
  const ids = new Uint32Array(buf, pos);
  return { info, vertices, indices, edge, ids };
}

export class Relief {
  constructor(canvas, paint, click, hover) {
    this.canvas = canvas;
    this.paint = paint;
    this.camera = new Camera();
    const gl = (this.gl = canvas.getContext('webgl2', { antialias: true, alpha: false }));
    if (!gl)
      throw Error(
        'WebGL 2 no está disponible. Activa la aceleración gráfica del navegador y vuelve a abrir el atlas.',
      );
    this.land = program(gl, VERT, FRAG);
    this.back = program(gl, BACK, PAPER);
    this.vao = gl.createVertexArray();
    this.positions = gl.createBuffer();
    this.index = gl.createBuffer();
    this.values = gl.createBuffer();
    this.previous = gl.createBuffer();
    this.clouds = new Clouds(document.querySelector('#vapor'), program);
    this.relief = 1;
    this.layer = 0;
    this.lines = true;
    this.borders = true;
    this.controls(click, hover);
    new ResizeObserver(() => this.resize()).observe(canvas);
    this.resize();
  }
  context(bytes) {
    const g = this.gl;
    g.activeTexture(g.TEXTURE0);
    g.bindTexture(g.TEXTURE_2D, g.createTexture());
    g.texImage2D(g.TEXTURE_2D, 0, g.RG8, 1792, 1792, 0, g.RG, g.UNSIGNED_BYTE, new Uint8Array(bytes));
    g.generateMipmap(g.TEXTURE_2D);
    this.invalidate();
  }
  resize() {
    const c = this.canvas,
      g = this.gl,
      w = c.clientWidth,
      h = c.clientHeight;
    const ratio = Math.min(window.devicePixelRatio || 1, 1.75);
    c.width = Math.round(w * ratio);
    c.height = Math.round(h * ratio);
    g.viewport(0, 0, c.width, c.height);
    this.camera.resize(w, h, this.scope === 'country' ? 16.9 : 14.6);
    this.invalidate();
  }
  mesh(data, scope, city) {
    this.scope = scope;
    this.city = city;
    const g = this.gl,
      { info, vertices, indices, edge, ids } = data;
    this.info = info;
    this.ids = ids;
    this.vertices = vertices;
    const count = info.vertices;
    const all = new Float32Array(vertices.length + edge.length * 8);
    all.set(vertices);
    const faces = new Uint32Array(indices.length + edge.length * 3);
    faces.set(indices);
    for (let j = 0; j < edge.length; j++) {
      all.set(vertices.subarray(edge[j] * 8, edge[j] * 8 + 8), (count + j) * 8);
      all[(count + j) * 8 + 2] = -0.23;
      if (j % 2 === 0)
        faces.set(
          [edge[j], edge[j + 1], count + j, count + j, edge[j + 1], count + j + 1],
          indices.length + j * 3,
        );
    }
    this.edge = edge;
    this.fields = new Int16Array((count + edge.length) * 2);
    g.bindVertexArray(this.vao);
    g.bindBuffer(g.ARRAY_BUFFER, this.positions);
    g.bufferData(g.ARRAY_BUFFER, all, g.STATIC_DRAW);
    for (const [i, n, offset] of [
      [0, 3, 0],
      [1, 4, 12],
    ]) {
      g.enableVertexAttribArray(i);
      g.vertexAttribPointer(i, n, g.FLOAT, false, 32, offset);
    }
    g.bindBuffer(g.ELEMENT_ARRAY_BUFFER, this.index);
    g.bufferData(g.ELEMENT_ARRAY_BUFFER, faces, g.STATIC_DRAW);
    g.bindBuffer(g.ARRAY_BUFFER, this.values);
    g.enableVertexAttribArray(2);
    g.vertexAttribPointer(2, 2, g.SHORT, false, 0, 0);
    g.bindBuffer(g.ARRAY_BUFFER, this.previous);
    g.enableVertexAttribArray(3);
    g.vertexAttribPointer(3, 2, g.SHORT, false, 0, 0);
    g.bufferData(g.ARRAY_BUFFER, this.fields, g.DYNAMIC_DRAW);
    g.bindVertexArray(null);
    this.clouds.mesh(this);
    this.fresh = true;
    this.camera.reset(true);
    this.camera.resize(
      this.canvas.clientWidth,
      this.canvas.clientHeight,
      scope === 'country' ? 16.9 : 14.6,
    );
    this.invalidate();
  }
  update(grid, temp, diff, duration = 0) {
    const a = this.fields,
      n = this.info.vertices;
    const g = this.gl;
    this.duration = this.fresh || !this.clouds.moving ? 0 : duration;
    this.fresh = false;
    if (this.duration) {
      g.bindBuffer(g.ARRAY_BUFFER, this.previous);
      g.bufferData(g.ARRAY_BUFFER, a, g.DYNAMIC_DRAW);
    }
    if (this.scope === 'country') a.set(grid);
    else if (this.scope === 'city') {
      for (let j = 0; j < n; j++) {
        a[j * 2] = Math.round(temp * 100);
        a[j * 2 + 1] = Math.round(diff * 100);
      }
    } else {
      for (let j = 0; j < n; j++) {
        const k = this.ids[j] * 2;
        a[j * 2] = grid[k];
        a[j * 2 + 1] = grid[k + 1];
      }
    }
    for (let j = 0; j < this.edge.length; j++) {
      const k = this.edge[j] * 2;
      a[(j + n) * 2] = a[k];
      a[(j + n) * 2 + 1] = a[k + 1];
    }
    this.transitionStart = performance.now();
    this.clouds.update(a, this.duration);
    g.bindBuffer(g.ARRAY_BUFFER, this.values);
    g.bufferData(g.ARRAY_BUFFER, a, g.DYNAMIC_DRAW);
    this.invalidate();
  }
  invalidate() {
    if (!this.frame)
      this.frame = requestAnimationFrame((t) => {
        this.frame = 0;
        const active = this.camera.step(this.last ? Math.max(1, t - this.last) : 16);
        this.last = active ? t : 0;
        if (this.info) this.draw();
        if (active || this.blend < 1) this.invalidate();
      });
  }
  draw() {
    const g = this.gl,
      cam = this.camera,
      q = cam.now,
      scale = cam.base * q.zoom;
    this.basis = cam.basis();
    const [a, b, c] = this.basis;
    const setup = (p) => {
      p.use();
      p.set('basis', 'Matrix3fv', false, [a[0], b[0], c[0], a[1], b[1], c[1], a[2], b[2], c[2]]);
      p.set('scale', '2f', (scale * 2) / cam.width, (scale * 2) / cam.height);
      p.set('pivot', '2f', q.x, q.y);
    };
    g.disable(g.DEPTH_TEST);
    g.clear(g.DEPTH_BUFFER_BIT);
    setup(this.back);
    this.back.set('country', '1i', this.scope === 'country');
    g.drawArrays(g.TRIANGLES, 0, 3);
    const p = this.land;
    setup(p);
    this.blend = this.duration
      ? Math.min(1, (performance.now() - this.transitionStart) / this.duration)
      : 1;
    p.set('blend', '1f', this.blend);
    p.set('vapor', '1i', !!this.clouds.gl && this.clouds.enabled && this.clouds.density > 0);
    p.set('layer', '1i', this.layer);
    p.set('city', '1i', this.scope === 'city');
    p.set('relief', '1f', this.relief);
    p.set('diffRange', '1f', this.history ? 3 : 6);
    p.set('borders', '1i', this.borders);
    p.set('isolines', '1i', this.lines);
    p.set(
      'palette[0]',
      '3fv',
      scales[this.layer].flatMap((hex) =>
        hex
          .slice(1)
          .match(/../g)
          .map((k) => parseInt(k, 16) / 255),
      ),
    );
    g.enable(g.DEPTH_TEST);
    g.bindVertexArray(this.vao);
    p.set('side', '1i', 0);
    g.drawElements(g.TRIANGLES, this.info.indices, g.UNSIGNED_INT, 0);
    p.set('side', '1i', 1);
    g.drawElements(g.TRIANGLES, this.edge.length * 3, g.UNSIGNED_INT, this.info.indices * 4);
    g.bindVertexArray(null);
    this.clouds.sync(this);
    this.paint();
  }
  project(pos) {
    const c = this.camera,
      q = c.now,
      s = c.base * q.zoom;
    const x = pos[0] - q.x,
      y = pos[1] - q.y,
      z = pos[2] * this.relief,
      [a, b] = this.basis;
    return [c.width / 2 + s * (x * a[0] + y * a[1]), c.height / 2 - s * (x * b[0] + y * b[1] + z * b[2])];
  }
  pick(px, py) {
    if (!this.basis) return;
    const c = this.camera,
      q = c.now,
      s = c.base * q.zoom,
      [a, b, d] = this.basis;
    const tx = (px - c.width / 2) / s,
      ty = (c.height / 2 - py) / s;
    const xyz = this.vertices;
    let hit = -1,
      front = -Infinity;
    const tolerance = Math.max((2.6 / s) ** 2, (this.scope === 'city' ? 0.035 : 0.022) ** 2);
    for (let i = 0; i < xyz.length; i += 8) {
      const x = xyz[i] - q.x,
        y = xyz[i + 1] - q.y,
        z = xyz[i + 2] * this.relief;
      const dx = x * a[0] + y * a[1] - tx;
      if (dx * dx > tolerance) continue;
      const dy = x * b[0] + y * b[1] + z * b[2] - ty;
      const depth = x * d[0] + y * d[1] + z * d[2];
      if (dx * dx + dy * dy < tolerance && depth > front) {
        hit = i;
        front = depth;
      }
    }
    if (hit < 0) return;
    return {
      region: xyz[hit + 7],
      alt: xyz[hit + 3],
      temp: this.fields[hit / 4] / 100,
      diff: this.fields[hit / 4 + 1] / 100,
      land: xyz[hit + 6],
      id: this.ids[hit / 8],
    };
  }
  controls(click, hover) {
    const el = this.canvas,
      cam = this.camera,
      points = new Map();
    let start,
      drag = false,
      spin = false;
    const local = (e) => {
      const r = el.getBoundingClientRect();
      return [e.clientX - r.left, e.clientY - r.top];
    };
    el.oncontextmenu = (e) => e.preventDefault();
    el.onpointerdown = (e) => {
      el.setPointerCapture(e.pointerId);
      start = local(e);
      points.set(e.pointerId, start);
      drag = points.size > 1;
      spin = e.button === 2 || e.shiftKey || this.rotate;
      hover();
      el.classList.add('drag');
    };
    el.onpointermove = (e) => {
      const point = local(e),
        prev = points.get(e.pointerId);
      if (!prev) {
        if (e.pointerType === 'mouse') hover(...point);
        return;
      }
      if (!drag && Math.hypot(point[0] - start[0], point[1] - start[1]) < 3) return;
      drag = true;
      const dx = point[0] - prev[0],
        dy = point[1] - prev[1];
      if (points.size === 2) {
        const other = [...points].find(([id]) => id !== e.pointerId)[1];
        const len = (p) => Math.max(10, Math.hypot(p[0] - other[0], p[1] - other[1]));
        cam.zoomAt((point[0] + other[0]) / 2, (point[1] + other[1]) / 2, len(point) / len(prev));
        cam.pan(dx / 2, dy / 2);
      } else if (spin) cam.orbit(dx, dy);
      else cam.pan(dx, dy);
      points.set(e.pointerId, point);
      this.invalidate();
    };
    el.onpointerup = (e) => {
      points.delete(e.pointerId);
      if (!points.size) {
        el.classList.remove('drag');
        if (!drag && e.button === 0) click(...local(e));
      }
    };
    el.onpointercancel = () => {
      points.clear();
      drag = true;
      el.classList.remove('drag');
    };
    el.onpointerleave = () => hover();
    el.addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        hover();
        cam.zoomAt(
          ...local(e),
          Math.exp(-Math.max(-190, Math.min(190, e.deltaY * (e.deltaMode ? 16 : 1))) * 0.0017),
        );
        this.invalidate();
      },
      { passive: false },
    );
  }
}
