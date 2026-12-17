"""Frozen, offline 16-bit patch benchmark against independent gallery JPEGs."""

import argparse, csv, gzip, hashlib, json, subprocess
import numpy as np
from run import ROOT, DIGEST, KEYS, render, rgb2lab, score, percentage, meets_goal

HASH = "a6b7dde7ffa7d568487305fe275c40a40fb0c50a1e6a22d0a47379d7fec72946"
LABELS = dict(
    lut8="8 位 LUT",
    lut16="16 位 LUT",
    guide="仅内嵌预览均值",
    point="16 位 + 预览中心",
    spatial="16 位 + 预览邻域",
    export="浏览器 PNG 实测",
)
GROUPS = ("3FR", "FFF")


def read(name, digest):
    raw = gzip.decompress((ROOT / name).read_bytes())
    if hashlib.sha256(raw).hexdigest() != digest:
        raise ValueError(f"Wrong measurements: {name}")
    return raw


def inputs():
    d = np.loadtxt(
        read("patches.csv.gz", DIGEST).splitlines(),
        delimiter=",",
        skiprows=1,
        dtype=int,
    )
    rows = np.repeat(d[:, :10], d[:, 10], axis=0)
    ids = rows[:, 0]
    src, old, target = np.hsplit(rows[:, 1:].astype(np.uint8), 3)
    features = np.frombuffer(read("precision.bin.gz", HASH), "<u2").reshape(len(ids), 9)
    if (
        not np.array_equal(np.rint(features[:, :3] / 257), src)
        or features[:, 3:].max() > 255
    ):
        raise ValueError("Mismatched patch records")
    a, b, t = [rgb2lab(q / 255.0) for q in (src, old, target)]
    eligible = np.minimum.reduce([np.hypot(q[:, 1], q[:, 2]) for q in (a, b, t)]) >= 10
    return ids, src, features, t, eligible


def evaluate(exports=None):
    ids, src, f, t, eligible = inputs()
    data = np.column_stack([f, np.where(ids < 8, 1, 2)]).astype("<u2")
    result = subprocess.run(
        ["node", str(ROOT / "precision.cjs")],
        input=data.tobytes(),
        stdout=subprocess.PIPE,
        check=True,
    )
    high, point, spatial = np.hsplit(
        np.frombuffer(result.stdout, "<u2").reshape(len(ids), 9) / 65535.0, 3
    )
    outputs = dict(
        lut8=render(src, 8) / 255.0,
        lut16=high,
        guide=f[:, 3:6] / 255.0,
        point=point,
        spatial=spatial,
    )
    if exports is not None:
        outputs["export"] = sample_exports(exports, ids)
    labs = {key: rgb2lab(q) for key, q in outputs.items()}
    photos = []

    def record(name, mask, raw):
        if not np.isfinite(list(raw.values())).all():
            raise ValueError("Invalid measurement")
        pct = {k: percentage(v) for k, v in raw.items()}
        return dict(
            name=name,
            n=int(mask.sum()),
            hue=int(eligible[mask].sum()),
            raw={k: v.tolist() for k, v in raw.items()},
            percent=pct,
            passed=meets_goal(pct["spatial"])
            and ("export" not in pct or meets_goal(pct["export"])),
        )

    for i in range(13):
        m = ids == i
        photos.append(
            record(
                f"{GROUPS[int(i>=8)]} {i:02}",
                m,
                {key: score(q[m], t[m], eligible[m]) for key, q in labs.items()},
            )
        )
    groups = []
    for j, part in enumerate([photos[:8], photos[8:]]):
        g = record(
            GROUPS[j],
            ids >= 8 if j else ids < 8,
            {key: np.mean([r["raw"][key] for r in part], axis=0) for key in outputs},
        )
        if (g["n"], g["hue"]) != [(9592, 3294), (54971, 9533)][j]:
            raise ValueError("Changed sample set")
        groups.append(g)
    return dict(
        metrics=KEYS,
        groups=groups,
        photos=photos,
        sha256=[DIGEST, HASH] + ([POSITIONS] if exports else []),
        passed=all(r["passed"] for r in photos + groups),
    )


# Release guardrails are independent of the much stricter user goal.
LIMITS = [[4.85, 3.13, 4.05, 4.12, 3.0], [4.86, 2.86, 4.70, 2.16, 2.8]]
POSITIONS = "abce6bf96046955f4761496b4585295c78a60a8452a258f4ede805af590c930e"


def sample_exports(path, ids):
    import cv2

    xy = (
        np.frombuffer(read("centers.bin.gz", POSITIONS), "<u2").reshape(len(ids), 2) / 2
    )
    dims = (
        [(2068, 1550)] * 4
        + [(1550, 2068)] * 2
        + [
            (2068, 1550),
            (1550, 2068),
            (1181, 885),
            (885, 1181),
            (885, 1181),
            (1181, 885),
            (752, 563),
        ]
    )
    pixels = np.empty((len(ids), 3))
    for i, (w, h) in enumerate(dims):
        m = ids == i
        file = path / f"real{i}.png"
        img = cv2.imread(str(file), cv2.IMREAD_UNCHANGED)
        if (
            img is None
            or img.dtype != np.uint16
            or img.shape != (h, w, 4)
            or img[:, :, 3].min() != 65535
        ):
            raise ValueError(f"Missing or invalid 16-bit RGBA export: {file}")
        if not (img[:, :, :3] % 257).any():
            raise ValueError(f"8-bit values in 16-bit container: {file}")
        size = ((6, 2) if w > h else (2, 6)) if i < 8 else (7, 7)
        blurred = cv2.blur(img[:, :, :3].astype("f"), size)
        pixels[m] = (
            cv2.remap(
                blurred, xy[m].astype("f").reshape(-1, 1, 2), None, cv2.INTER_LINEAR
            )[:, 0, ::-1]
            / 65535
        )
    return pixels


def failures(r):
    errors = []
    for j, g in enumerate(r["groups"]):
        for mode in ("spatial", "export"):
            if mode not in g["percent"]:
                continue
            limits = (
                LIMITS[j]
                if mode == "spatial"
                else [[4.85, 3.13, 4.05, 4.12, 3.0], [4.50, 2.80, 4.25, 2.12, 2.75]][j]
            )
            for key, v, limit in zip(KEYS, g["percent"][mode], limits):
                if v > limit:
                    errors.append(f"{g['name']} {mode} {key} {v:.4f}% > {limit}%")
    for photo in r["photos"]:
        for mode in ("spatial", "export"):
            if (
                mode in photo["percent"]
                and photo["percent"][mode][0] > photo["percent"]["lut8"][0] + 0.8
            ):
                errors.append(f"{photo['name']} {mode} DE00 regression > 0.8")
    return errors


def save(r, path):
    path.mkdir(parents=True, exist_ok=True)
    (path / "precision.json").write_text(json.dumps(r, indent=2, allow_nan=False))
    with (path / "precision.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["group_or_id", "mode", "n", "hue_n", *KEYS, *[k + "_pct" for k in KEYS]]
        )
        for q in r["groups"] + r["photos"]:
            for k in q["raw"]:
                writer.writerow(
                    [q["name"], k, q["n"], q["hue"], *q["raw"][k], *q["percent"][k]]
                )
    template = (ROOT / "precision.tpl").read_text()
    (path / "precision.html").write_text(
        template.replace("__REPORT__", json.dumps(r, allow_nan=False)).replace(
            "__LABELS__", json.dumps(LABELS)
        )
    )


def main():
    from pathlib import Path

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument(
        "--exports", type=Path, help="also measure 13 real browser PNGs"
    )
    parser.add_argument("--goal", action="store_true")
    args = parser.parse_args()
    r = evaluate(args.exports)
    errors = failures(r)
    r["regressions"] = errors
    if args.output:
        save(r, args.output)
    for g in r["groups"]:
        for mode in ("lut8", "spatial", "export"):
            if mode in g["percent"]:
                print(
                    g["name"], mode, " ".join(f"{x:.3f}%" for x in g["percent"][mode])
                )
    print(
        "Strict <1%:",
        "PASS" if r["passed"] else "FAIL",
        "| regression:",
        errors or "OK",
    )
    return 1 if errors else 2 if args.goal and not r["passed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
