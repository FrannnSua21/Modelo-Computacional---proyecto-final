"""Captura opcional del framebuffer con imageio-ffmpeg. Ejecutar como módulo."""

import sys
import time

import imageio_ffmpeg


def record():
    sys.argv.append("--test")
    from visor.__main__ import Viewer, gl

    v = Viewer()
    while v.busy:
        time.sleep(0.1)
        v.tick(0)
    w, h = v.get_framebuffer_size()
    pixels = (gl.GLubyte * (w * h * 3))()
    fps = 18
    out = imageio_ffmpeg.write_frames(
        "results/atlas.mp4",
        (w, h),
        fps=fps,
        codec="libx264",
        pix_fmt_in="rgb24",
        pix_fmt_out="yuv420p",
        macro_block_size=2,
        output_params=["-vf", "vflip", "-preset", "veryfast", "-movflags", "+faststart"],
    )
    out.send(None)
    frame = 0

    def show(n):
        nonlocal frame
        for _ in range(n):
            v.animation_time = frame / fps
            v.on_draw()
            gl.glReadPixels(0, 0, w, h, gl.GL_RGB, gl.GL_UNSIGNED_BYTE, pixels)
            out.send(bytes(pixels))
            frame += 1

    try:
        show(3 * fps)
        v.command("effect")
        show(2 * fps)
        v.command(("page", "history"))
        v.command(("layer", 1))
        v.playing = True
        for j in range(v.last + 1):
            v.set_frame(j)
            show(3)
        v.playing = False
        show(fps)
        v.command(("layer", 0))
        v.command(("city", 20))
        show(fps * 2)
        v.command(("scope", "region"))
        show(fps * 2)
        v.command(("scope", "country"))
        v.command(("page", "model"))
        show(fps * 3)
        print(frame, "fotogramas")
    finally:
        out.close()
        v.close()


if __name__ == "__main__":
    record()
