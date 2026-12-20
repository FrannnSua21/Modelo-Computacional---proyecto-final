"""Prepara el relieve de contexto de los países vecinos y del fondo marino."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from PIL import Image


def tile(pair):
    x,y = pair
    path = Path(f"results/{x}-{y}.png")
    if not path.exists():
        url = f"https://s3.amazonaws.com/elevation-tiles-prod/terrarium/6/{x}/{y}.png"
        with urlopen(url, timeout=30) as response:
            path.write_bytes(response.read())
    rgb = np.asarray(Image.open(path).convert("RGB"), dtype=np.int32)
    return rgb[:,:,0]*256 + rgb[:,:,1] - 32768


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=4) as pool:
        tiles = list(pool.map(tile, [(x,y) for y in range(30,37) for x in range(15,22)]))
    z = np.vstack([np.hstack(tiles[i:i+7]) for i in range(0,49,7)])
    dy,dx = np.gradient(z.astype(float))
    shade = np.clip(128 + .18*(dx+dy), 0, 255)
    sea = np.clip(125 + z/70, 0, 125)
    land = np.clip(130 + z/48, 130, 255)
    # Dos canales de textura. El origen de OpenGL se sitúa abajo a la izquierda.
    np.savez_compressed("visor/context.npz",
                        texture=np.dstack((np.where(z<=0,sea,land),shade))[::-1].astype("uint8"))
