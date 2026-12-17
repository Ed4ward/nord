"""Verify original source and target crops locally. No network activity."""

import argparse, io, json
from pathlib import Path
import numpy as np
from PIL import Image, ImageOps, ImageCms

root = Path(__file__).resolve().parent
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("files", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
args.output.mkdir(exist_ok=True, parents=True)
if any(args.output.iterdir()):
    raise ValueError("Use an empty destination")
rows = np.loadtxt(root / "multi.csv", delimiter=",", skiprows=1, dtype=int)
for pair in json.loads((root / "multi-sources.json").read_text()):
    i = pair["id"]
    points = rows[rows[:, 0] == i]
    for key, pos, rgb in [("input", 7, 1), ("target", 9, 4)]:
        path = args.files / (pair[key] + ".jpg")
        with Image.open(path) as file:
            im = ImageOps.exif_transpose(file)
            if "icc_profile" in im.info:
                profile = ImageCms.ImageCmsProfile(io.BytesIO(im.info["icc_profile"]))
                im = ImageCms.profileToProfile(
                    im, profile, ImageCms.createProfile("sRGB"), outputMode="RGB"
                )
            im = im.convert("RGB")
            im.thumbnail((1100, 1100))
            a = np.asarray(im)
            for row in points:
                x, y = row[pos : pos + 2]
                m = np.median(a[y - 7 : y + 8, x - 7 : x + 8].reshape(-1, 3), 0)
                if not np.array_equal(m, row[rgb : rgb + 3]):
                    raise ValueError(f"Changed colours in {path}, pair {i}")
            if key == "input":
                im.save(args.output / f"{i}.png")
print(f"Confirmed both sides of {len(rows)} matched regions")
