"""Renderizado OpenGL del atlas. Coordenadas locales en grados equivalentes."""

import numpy as np
from pyglet import gl
from pyglet.graphics.shader import Shader, ShaderProgram

from .heat import Plumes
from .weather import ROOT

LAYERS = ("Temperatura", "Cambio 1 h", "Altitud")
TICKS = (
    (0, 6, 12, 18, 24, 30, 36),
    (-6, -4, -2, 0, 2, 4, 6),
    (0, 1000, 2000, 3000, 4000, 5000, 6000),
)
COLORS = (
    ("484782", "5677b5", "a3bcdf", "f6e5b9", "f8b151", "e95127", "9c102b"),
    ("243d80", "547fbf", "b4caed", "f9f4e9", "ffc67b", "e6653c", "a01130"),
    ("938455", "c5ae6e", "e2c496", "be8c63", "966245", "8f7977", "fff8ec"),
)
PALETTES = [[tuple(bytes.fromhex(c)) for c in row] for row in COLORS]

QUAD = """#version 330 core
in vec2 position;
out vec2 uv;
void main(){
    uv=position;
    gl_Position=vec4(position,0.,1.);
}"""

CONTEXT = """#version 330 core
uniform sampler2D terrain;
uniform int localView;
uniform vec2 offset, inverseScale, rotation;
in vec2 uv;
out vec4 color;
void main(){
    vec2 p=(uv-offset)*inverseScale;
    vec2 xy=mat2(rotation.x,-rotation.y,rotation.y,rotation.x)*p;
    vec2 geo=vec2(xy.x/.985-75.,clamp(xy.y-9.4,-80.,80.));
    vec2 tile=vec2((geo.x+180.)/360.*64.-15., 5.+asinh(tan(radians(geo.y)))*10.185916)/7.;
    vec2 tex=texture(terrain,tile).rg;
    vec2 edge=min(tile,1.-tile);
    float fade=smoothstep(0.,.09,min(edge.x,edge.y));
    vec3 ocean=mix(vec3(.75,.81,.88),vec3(.89,.92,.95),tex.x*2.);
    vec3 land=vec3(.91,.898,.856)+(tex.x-.51)*.09;
    vec3 paper=vec3(.967,.956,.926);
    vec3 base=mix(ocean,land,smoothstep(.488,.51,tex.x))*(.81+.38*tex.y);
    base=mix(paper,base,fade);
    if(localView!=0) base=paper-.028*dot(uv,uv);
    vec2 grid=abs(fract(geo/2.+.5)-.5)*2./max(fwidth(geo),vec2(.0001));
    if(localView==0) base-=.055*(1.-smoothstep(0.,1.,min(grid.x,grid.y)));
    color=vec4(base,1.);
}"""

VERT = """#version 330 core
in vec3 position;
in float light, temp, region, rim, meters, built, water;
uniform vec3 rightAxis, upAxis, depthAxis;
uniform vec2 offset;
uniform float selected;
uniform int passId, layer;
out float heat, shade, elevation, border, urban, lake;
void main(){
    vec3 p=position;
    elevation=meters; urban=built; lake=water;
    if(passId==1) p.z=-.44;
    gl_Position=vec4(offset+vec2(dot(rightAxis,p),dot(upAxis,p)),dot(depthAxis,p),1.);
    heat=layer==2 ? elevation/1000. : (layer==1 ? temp*.5+3. : temp/6.);
    shade=light*((selected<0. || abs(selected-region)<.5)?1.:.32);
    border=rim;
}"""
FRAG = """#version 330 core
in float shade, heat, elevation, border, urban, lake;
out vec4 color;
uniform vec3 palette[7];
uniform int passId, contours, boundaries, cityView, layer;
void main(){
    if(passId==1){ color=vec4(.67,.63,.58,1.); return; }
    float p=clamp(heat,0.,6.);
    int i=min(5,int(p));
    vec3 base=mix(palette[i],palette[i+1],p-float(i))*shade;
    if(passId==2){
        base=mix(vec3(.49,.40,.34),vec3(.77,.65,.54),smoothstep(-.32,.12,elevation/6100.));
        base+=.025*step(.87,fract(elevation/650.));
    }else{
        float dist=abs(fract(elevation/1000.+.5)-.5)*1000.;
        float span=max(1.,fwidth(elevation));
        if(contours==1 && elevation>500.)
            base*=1.-.38*(1.-smoothstep(0.,span,dist))*clamp(600./span,0.,1.);
        if(cityView==1 && layer!=2){
            vec3 cover=mix(vec3(.91,.87,.78)*shade,vec3(.75,.83,.91),smoothstep(.25,.65,lake));
            float settlement=smoothstep(.22,.63,urban);
            vec3 streets=mix(vec3(.28,.19,.17),base,smoothstep(.22,.68,urban));
            base=mix(cover,streets,settlement);
        }
        if(boundaries==1) base=mix(base,vec3(.24,.115,.08),border*.55);
    }
    color=vec4(base,1.);
}"""


def program(vertex, fragment):
    return ShaderProgram(Shader(vertex, "vertex"), Shader(fragment, "fragment"))


class Renderer:
    def __init__(self):
        self.back = program(QUAD, CONTEXT)
        self.quad = self.back.vertex_list(
            4, gl.GL_TRIANGLE_STRIP, position=("f", [-1, -1, 1, -1, -1, 1, 1, 1])
        )
        self.texture = gl.GLuint()
        gl.glGenTextures(1, self.texture)
        gl.glActiveTexture(gl.GL_TEXTURE0)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.texture)
        with np.load(ROOT / "context.npz") as data:
            tex = np.ascontiguousarray(data["texture"])
        gl.glTexImage2D(
            gl.GL_TEXTURE_2D,
            0,
            gl.GL_RG8,
            tex.shape[1],
            tex.shape[0],
            0,
            gl.GL_RG,
            gl.GL_UNSIGNED_BYTE,
            tex.ctypes.data,
        )
        gl.glGenerateMipmap(gl.GL_TEXTURE_2D)
        self.shader = program(VERT, FRAG)
        self.plumes = Plumes()
        self.mesh = None

    def attach(self, t):
        if self.mesh is not None:
            self.mesh.delete()
            self.side.delete()
        self.plumes.attach(t)
        self.mesh = self.shader.vertex_list_indexed(
            len(t.xyz),
            gl.GL_TRIANGLES,
            t.faces.ravel().tolist(),
            position=("f", t.xyz.ravel().tolist()),
            light=("f", t.light.tolist()),
            rim=("f", t.border.tolist()),
            meters=("f", t.altitude.tolist()),
            built=("f", (t.cover == 50).astype(float).tolist()),
            water=("f", (t.cover == 80).astype(float).tolist()),
            region=("f", t.region.tolist()),
            temp=("f", [0.0] * len(t.xyz)),
        )
        # Cierra los lados de la malla con una pared hasta la base.
        edges = np.vstack((t.faces[:, [0, 1]], t.faces[:, [1, 2]], t.faces[:, [2, 0]])).astype(np.int64)
        codes = edges.min(1) * len(t.xyz) + edges.max(1)
        _, ids, count = np.unique(codes, return_index=True, return_counts=True)
        top = t.xyz[edges[ids[count == 1]]].reshape(-1, 3)
        bottom = top.copy()
        bottom[:, 2] = -0.31
        side = np.column_stack((top.reshape(-1, 6), bottom.reshape(-1, 6))).reshape(-1, 3)
        faces = np.arange(0, len(side), 4)[:, None] + [0, 1, 2, 2, 1, 3]
        self.side = self.shader.vertex_list_indexed(
            len(side), gl.GL_TRIANGLES, faces.ravel().tolist(), position=("f", side.ravel().tolist())
        )

    def update(self, v):
        values = v.surface.values(v)
        self.mesh.temp[:] = values.tolist()
        self.plumes.mesh.temp[:] = np.repeat(values[self.plumes.samples], 4).tolist()

    def draw(self, v):
        offset = v.axes[-1]
        self.back.use()
        gl.glActiveTexture(gl.GL_TEXTURE0)
        gl.glBindTexture(gl.GL_TEXTURE_2D, self.texture)
        self.back["terrain"] = 0
        self.back["localView"] = int(v.scope != "country")
        self.back["offset"] = tuple(offset)
        self.back["inverseScale"] = (
            v.width / (2 * v.map_scale),
            v.height / (2 * v.map_scale * np.cos(v.pitch)),
        )
        self.back["rotation"] = (np.cos(v.angle), np.sin(v.angle))
        self.quad.draw(gl.GL_TRIANGLE_STRIP)
        self.back.stop()
        gl.glEnable(gl.GL_DEPTH_TEST)
        s = self.shader
        s.use()
        for name, axis in zip(("rightAxis", "upAxis", "depthAxis", "offset"), v.axes):
            s[name] = tuple(axis)
        s["selected"] = float(v.city if v.focus else -1)
        s["palette"] = [tuple(c / 255 for c in rgb) for rgb in PALETTES[v.layer]]
        s["layer"] = v.layer
        s["cityView"] = int(v.scope == "city")
        s["boundaries"] = int(v.boundaries)
        s["contours"] = int(v.contours)
        for mode, mesh in ((1, self.mesh), (2, self.side), (0, self.mesh)):
            s["passId"] = mode
            mesh.draw(gl.GL_TRIANGLES)
        s.stop()
        self.plumes.draw(v)
        gl.glDisable(gl.GL_DEPTH_TEST)
