"""Re-evaluate the frozen adaptive model and search for conservative adjustments."""

import hashlib, json, subprocess, argparse, csv
from pathlib import Path
from itertools import product
import numpy as np
from run import ROOT, score, percentage, meets_goal, rgb2lab, KEYS

HASHES = {
    "multi-scenes.json": "90506c67a6c8a2f1c5d3b901bb1e4bab04146c00d770274535f08349dd44ed75",
    "multi-sources.json": "6a1a1747032e574aaa14435ee491db93b6f6f90eb80b27d339efae3aeba60559",
    "multi.csv": "2004219165de5ec381ecee03a1a0396ce2dca7a32813d2e3b53053099d714c8e",
}
for name, digest in HASHES.items():
    if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
        raise ValueError("Changed fixture: " + name)
PHOTOS = json.loads((ROOT / "multi-sources.json").read_text())
FRAMES = json.loads((ROOT / "multi-scenes.json").read_text())
DATA = np.loadtxt(ROOT / "multi.csv", delimiter=",", skiprows=1, dtype=int)
if len(PHOTOS) != 25 or len(DATA) != 4744 or len(np.unique(DATA[:, 0])) != 25:
    raise ValueError("Changed sample count")
BASE = [[1, 1], [1, 1], [1, 1]]
OPTIONS = [
    list(product([-1.5, -1, -0.75, -0.5, 0, 0.5, 1], [1])),
    list(product([0, 0.5, 1], [0, 0.5, 1])),
    list(product([0, 0.5, 1], [0, 0.5, 1])),
]


def rgb(data, p):
    return data[data[:, 0] == p["id"], 1:7]


def job(p, data, profiles, model=None):
    return dict(
        pixels=rgb(data, p)[:, :3].tolist(),
        scene=FRAMES[str(p["id"])],
        protect=p["mode"] == "protect",
        profiles=profiles,
        model=model,
    )


def render(jobs, check=None):
    z = json.loads(
        subprocess.run(
            ["node", str(ROOT / "multi.cjs")],
            input=json.dumps(dict(jobs=jobs, check=check)).encode(),
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
    )
    if len(z) != len(jobs):
        raise ValueError("Missing jobs")
    return z


def measure(values, outputs):
    a, b = [rgb2lab(x / 255.0) for x in np.hsplit(values, 2)]
    valid = (
        np.minimum(np.linalg.norm(a[:, 1:], axis=1), np.linalg.norm(b[:, 1:], axis=1))
        >= 10
    )
    return int(valid.sum()), np.stack(
        [score(rgb2lab(np.asarray(x) / 255.0), b, valid) for x in outputs]
    )


def trials():
    profiles = [BASE]
    indices = []
    for j, options in enumerate(OPTIONS):
        part = []
        for opt in options:
            cand = BASE.copy()
            cand[j] = list(opt)
            if cand not in profiles:
                profiles.append(cand)
            part.append(profiles.index(cand))
        indices.append(part)
    jobs = [job(p, DATA, profiles) for p in PHOTOS]
    results = []
    for p, outputs in zip(PHOTOS, render(jobs)):
        v = rgb(DATA, p)
        h, metrics = measure(v, outputs)
        if h != p["hue"] or len(v) != p["n"] or not np.isfinite(metrics).all():
            raise ValueError("Invalid patch measurement")
        results.append(metrics)
    return np.array(results), indices


def avg(photos, data):
    # Equal weight for each source, then each shared scene within it, then each camera pair.
    def by(items, key):
        return [
            [i for i in items if photos[i][key] == v]
            for v in sorted({photos[i][key] for i in items})
        ]

    return np.mean(
        [
            np.mean([np.mean(data[g], 0) for g in by(pub, "group")], 0)
            for pub in by(range(len(photos)), "publication")
        ],
        0,
    )


def choose(metrics, indices, exclude=None):
    include = [i for i, p in enumerate(PHOTOS) if p["publication"] != exclude]
    means = avg([PHOTOS[i] for i in include], metrics[include])
    fitted = []
    history = []
    for j, opts in enumerate(OPTIONS):
        # Rank on L*, C* or angular error for the corresponding adjustment.
        cand = sorted(
            [(float(means[i, j + 2]), list(o)) for i, o in zip(indices[j], opts)]
        )
        history.append(cand)
        fitted.append(np.mean([o for _, o in cand[:3]], 0).round(6).tolist())
    return fitted, history


def summarize(name, meta, metrics, modes):
    raw = {k: v.tolist() for k, v in zip(modes, metrics)}
    if not np.isfinite(metrics).all():
        raise ValueError("Invalid color metric")
    return dict(
        name=name,
        n=sum(p["n"] for p in meta),
        hue=sum(p["hue"] for p in meta),
        pairs=len(meta),
        raw=raw,
        percent={k: percentage(v) for k, v in raw.items()},
    )


def aggregate(meta, scores, modes):
    def rows(key):
        result = []
        for name in sorted(set(p[key] for p in meta)):
            ids = [i for i, p in enumerate(meta) if p[key] == name]
            items = [meta[i] for i in ids]
            result.append(summarize(name, items, avg(items, scores[ids]), modes))
        return result

    photos = [summarize(str(p["id"]), [p], m, modes) | p for p, m in zip(meta, scores)]
    return dict(
        total=summarize("全部", meta, avg(meta, scores), modes),
        sources=rows("publication"),
        brands=rows("brand"),
        groups=rows("group"),
        photos=photos,
    )


def legacy(profile):
    # Repeat the original daylight holdouts, with identical fold-specific priors on both sides.
    import daylight as d

    extra = np.loadtxt(ROOT / "day-extra.csv", delimiter=",", skiprows=1, dtype=int)
    fixture = np.c_[d.IDS, np.rint(d.SRC * 255), np.rint(d.REF * 255)].astype(int)
    reports = []
    for data, groups in [
        (fixture, d.GROUPS),
        (extra, [[1, 2, 3], [7, 8, 9], [10, 11], [12, 13], [28]]),
    ]:
        pics = []
        jobs = []
        for k, g in enumerate(groups):
            model = d.train_model([k] if data is fixture else [])[0]
            for i in g:
                p = dict(
                    id=i,
                    publication="legacy",
                    brand="Fujifilm" if i < 20 else "OPPO",
                    group=str(k),
                    mode="protect" if data is extra else "day",
                )
                pics.append(p)
                jobs.append(job(p, data, [BASE, profile], model))
        out = []
        for p, ys in zip(pics, render(jobs)):
            v = rgb(data, p)
            n, s = measure(v, [v[:, :3], *ys])
            out.append(s)
            p.update(n=len(v), hue=n)
        reports.append(aggregate(pics, np.array(out), ["input", "old", "new"]))
    return reports


def extract(path, p, points):
    import cv2

    src = cv2.imread(str(path / (str(p["id"]) + ".png")), cv2.IMREAD_UNCHANGED)
    if (
        src is None
        or src.dtype != np.uint8
        or src.ndim != 3
        or src.shape[2] not in (3, 4)
    ):
        raise ValueError(f"Missing RGB8 PNG {p['id']}")
    out = []
    for x, y in points:
        patch = src[y - 7 : y + 8, x - 7 : x + 8, :3]
        if patch.shape != (15, 15, 3):
            raise ValueError("Invalid image dimensions")
        out.append(np.median(patch.reshape(-1, 3), 0)[::-1])
    return np.array(out)


def accepted(rep):
    for suite in [rep, *rep["legacy"]]:
        for p in [
            suite["total"],
            *suite["photos"],
            *suite["brands"],
            *suite["sources"],
            *suite["groups"],
        ]:
            for k in ("new", "published", "browser"):
                if k in p["percent"] and not meets_goal(p["percent"][k]):
                    return False
    return True


def regression(rep):
    issues = []
    for row in [rep["total"], *[v["total"] for v in rep["legacy"]]]:
        if np.any(
            np.array(row["percent"]["new"]) > np.array(row["percent"]["old"]) + 1e-6
        ):
            issues.append(f"Metric regression on {row['pairs']} pairs")
    for p in rep["photos"]:
        q = p["percent"]
        if q["new"][0] > q["old"][0] + 0.65:
            issues.append(f"Pair {p['id']} DE00 regression")
        if "browser" in q and abs(q["browser"][0] - q["new"][0]) > 0.65:
            issues.append(f"Pair {p['id']} export deviates")
    return issues


def evaluate(tuning, inputs=None, exports=None):
    metrics, indices = tuning
    profile, history = choose(metrics, indices)
    folds = {}
    for pub in sorted({p["publication"] for p in PHOTOS}):
        model, log = choose(metrics, indices, pub)
        folds[pub] = dict(model=model, ranking=log)
    jobs = [
        job(p, DATA, [BASE, folds[p["publication"]]["model"], profile]) for p in PHOTOS
    ]
    modes = ["input", "old", "new", "published"] + (["browser"] if exports else [])
    scores = []
    for p, images in zip(PHOTOS, render(jobs, check=profile)):
        v = rgb(DATA, p)
        xy = DATA[DATA[:, 0] == p["id"], 7:9]
        if inputs and not np.array_equal(extract(inputs, p, xy), v[:, :3]):
            raise ValueError("Source mismatch")
        outputs = [v[:, :3], *images]
        if exports:
            outputs.append(extract(exports, p, xy))
        n, s = measure(v, outputs)
        if n != p["hue"]:
            raise ValueError("Incorrect hue mask")
        scores.append(s)
    result = aggregate(PHOTOS, np.array(scores), modes)
    result.update(
        model=profile,
        history=history,
        folds=folds,
        legacy=legacy(profile),
        hashes=HASHES,
        metrics=KEYS,
    )
    result.update(passed=accepted(result), regressions=regression(result))
    return result


def save(report, path):
    path.mkdir(parents=True, exist_ok=True)
    (path / "multi.json").write_text(
        json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False)
    )
    with (path / "multi.csv").open("w", encoding="utf-8-sig", newline="") as file:
        out = csv.writer(file)
        out.writerow(
            [
                "suite",
                "level",
                "name",
                "n",
                "hue",
                "mode",
                *KEYS,
                *[k + "_pct" for k in KEYS],
            ]
        )
        for tag, suite in zip(
            ["expanded", "legacy-day", "legacy-extra"], [report, *report["legacy"]]
        ):
            for level in ["total", "brands", "sources", "groups", "photos"]:
                for p in ([suite[level]] if level == "total" else suite[level]):
                    for k, v in p["raw"].items():
                        out.writerow(
                            [
                                tag,
                                level,
                                p["name"],
                                p["n"],
                                p["hue"],
                                k,
                                *v,
                                *p["percent"][k],
                            ]
                        )
    data = {k: v for k, v in report.items() if k not in ("history", "folds")}
    (path / "multi.html").write_text(
        (ROOT / "multi.tpl")
        .read_text()
        .replace("__DATA__", json.dumps(data, allow_nan=False).replace("<", "\\u003c"))
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fit-only", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--inputs", type=Path)
    parser.add_argument("--exports", type=Path)
    parser.add_argument("--goal", action="store_true")
    args = parser.parse_args()
    tuning = trials()
    if args.fit_only:
        print(json.dumps(choose(*tuning)[0]))
        raise SystemExit()
    rep = evaluate(tuning, args.inputs, args.exports)
    if args.output:
        save(rep, args.output)
    for row in [rep["total"], *[v["total"] for v in rep["legacy"]]]:
        for key, v in row["percent"].items():
            print(row["pairs"], key, *[f"{x:.3f}%" for x in v])
    print(
        "Strict <1%:",
        "PASS" if rep["passed"] else "FAIL",
        "| regression:",
        rep["regressions"] or "OK",
    )
    raise SystemExit(
        1 if rep["regressions"] else 2 if args.goal and not rep["passed"] else 0
    )
