"""Preparación reproducible de la malla nacional. Ejecutar desde la raíz."""
import json
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

root = Path("results")
features = json.loads((root/"peru.json").read_bytes())["features"]
mask = Image.new("L", (630, 855))
draw = ImageDraw.Draw(mask)
for i, feature in enumerate(features, 1):
    geo = feature["geometry"]
    parts = geo["coordinates"]
    for polygon in parts if geo["type"] == "MultiPolygon" else [parts]:
        for j, ring in enumerate(polygon):
            draw.polygon([((lon+82)*45, -lat*45) for lon, lat in ring], i if j==0 else 0)
regions = np.asarray(mask)
y,x = np.nonzero(regions)
lon = x/45-82
lat = -y/45
tiles = np.vstack([np.hstack([np.asarray(Image.open(root/f"{a}-{b}.png").convert("RGB"))
                    for a in range(17,20)]) for b in range(32,36)])
u = ((lon+180)/360*64-17)*256
v = -np.arcsinh(np.tan(np.radians(lat)))*8192/np.pi
rgb = tiles[v.astype(int),u.astype(int)].astype(float)
height = np.maximum(0,rgb[:,0]*256+rgb[:,1]-32768)
cities = np.array([[6.23,77.87],[9.53,77.53],[13.64,72.88],[16.4,71.54],[13.16,74.22],
 [7.16,78.51],[12.06,77.13],[13.53,71.97],[12.79,74.97],[9.93,76.24],[14.07,75.73],
 [12.07,75.21],[8.11,79.03],[6.77,79.84],[12.05,77.04],[3.75,73.25],[12.59,69.19],
 [17.19,70.94],[10.68,76.26],[5.19,80.63],[15.84,70.02],[6.03,76.97],[18.01,70.25],
 [3.57,80.45],[8.38,74.55]])
sites = list(-cities)
for r,c in zip(y,x):
    if r%36==18 and c%36==18 and np.min(((cities-[r/45,82-c/45])**2).sum(1))>.07:
        sites.append([-r/45,c/45-82])
sites=np.round(sites,4)
print(len(sites),np.unique(regions))
np.savez_compressed("visor/peru.npz",regions=regions,height=height.astype("int16"),sites=sites)
