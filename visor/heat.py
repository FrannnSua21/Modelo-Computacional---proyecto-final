"""Penachos procedurales. Representan intensidad térmica, no incendios ni emisiones."""

import time

import numpy as np
from pyglet import gl
from pyglet.graphics.shader import Shader, ShaderProgram

VERT = """#version 330 core
in vec3 origin;
in vec2 corner;
in float seed, temp;
uniform vec3 rightAxis,upAxis,depthAxis;
uniform vec2 offset, pixel;
uniform float clockTime, factor;
uniform int style;
out vec2 p;
out float phase, strength;
void main(){
    strength=smoothstep(1.,37.,temp);
    phase=clockTime*(1.25+strength*2.1+fract(seed)*.7)+seed;
    vec2 center=offset+vec2(dot(rightAxis,origin),dot(upAxis,origin));
    float h=(11.+strength*66.)*(.72+.28*fract(seed*9.)+.12*sin(phase))*factor;
    float width=h*(style==1?.34:.54);
    vec2 shift=vec2(corner.x*width,corner.y*h);
    p=corner;
    gl_Position=vec4(center+pixel*shift,dot(depthAxis,origin)-.004-.04*p.y,1.);
}"""

FRAG = """#version 330 core
in vec2 p;
in float phase,strength;
out vec4 color;
uniform int style;
void main(){
    float y=p.y;
    float wave=sin(8.*y-phase)+.5*sin(15.*y-phase*1.35);
    float x=p.x-.26*y*wave-.13*y;
    float tail=1.-y;
    float result;
    vec3 rgb;
    if(style==1){
        float width=.46*pow(tail,.78)+.04;
        float tongue=.5+.5*sin(phase*2.-y*12.+x*5.);
        result=(1.-smoothstep(.05,width+.08,abs(x)))*tail*(.64+.36*tongue);
        rgb=mix(vec3(.87,.10,.014),vec3(1.,.99,.65),pow(result,1.7));
        rgb=mix(rgb,vec3(1.,.53,.03),.24);
    }else{
        float cloud=sin(8.*x+wave+phase*.5)+sin(12.*y-phase+x*2.);
        float d=abs(x)/(.2+y*.65);
        result=(1.-smoothstep(.04,1.,d))*tail*(.58+.16*cloud);
        rgb=mix(vec3(.82,.38,.13),vec3(.42,.35,.37),smoothstep(0.,.6,y));
    }
    color=vec4(rgb,result*smoothstep(0.,.095,y)*(.12+.84*strength));
}"""


class Plumes:
    def __init__(self):
        self.program = ShaderProgram(Shader(VERT, "vertex"), Shader(FRAG, "fragment"))
        self.mesh = None
        self.start = time.monotonic()

    def attach(self, surface):
        if self.mesh is not None:
            self.mesh.delete()
        rng = np.random.default_rng(42)
        n = min(550 if surface.scope != "city" else 165, len(surface.sources))
        self.samples = rng.choice(surface.sources, n, replace=False)
        pos = surface.xyz[self.samples]
        self.mesh = self.program.vertex_list_indexed(
            n * 4,
            gl.GL_TRIANGLES,
            (np.arange(n)[:, None] * 4 + [0, 1, 2, 2, 1, 3]).ravel().tolist(),
            origin=("f", np.repeat(pos, 4, axis=0).ravel().tolist()),
            corner=("f", [-1, 0, 1, 0, -1, 1, 1, 1] * n),
            seed=("f", np.repeat(rng.uniform(0, 100, n), 4).tolist()),
            temp=("f", [0.0] * n * 4),
        )

    def draw(self, v):
        if not v.effect or v.layer != 0:
            return
        shader = self.program
        shader.use()
        for name, axis in zip(("rightAxis", "upAxis", "depthAxis", "offset"), v.axes):
            shader[name] = tuple(axis)
        shader["style"] = v.effect
        shader["clockTime"] = float(getattr(v, "animation_time", time.monotonic() - self.start) % 4096)
        shader["pixel"] = (2 / v.width, 2 / v.height)
        shader["factor"] = float(min(1.7, v.zoom**0.5) * min(1.3, v.height / 830))
        gl.glEnable(gl.GL_BLEND)
        gl.glBlendFunc(gl.GL_SRC_ALPHA, gl.GL_ONE_MINUS_SRC_ALPHA)
        gl.glDepthMask(gl.GL_FALSE)
        self.mesh.draw(gl.GL_TRIANGLES)
        gl.glDepthMask(gl.GL_TRUE)
        gl.glDisable(gl.GL_BLEND)
        shader.stop()
