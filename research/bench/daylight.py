"""Source-only daylight calibration. Refit under nested scene holdout, then run the app LUT."""

import argparse, csv, hashlib, json, subprocess, sys
from pathlib import Path
import numpy as np
from run import ROOT, score, percentage, meets_goal, rgb2lab, KEYS

sys.path.insert(0, str(ROOT.parent))
from reproduce import daylight_data

DIGESTS = {
    "day-locations.json": "93795b6713e97f3c8925a2801c20951c8d63db96b24075f4527b38ad458dc92b",
    "day-extra.csv": "34f2af2e3b5d41c61b6ee033544e3ff3a3a59d7f6f2d9663ac76f8dae3566bf9",
    "day-extra.json": "eeaafc399b885638b4ea31a0322814458e8a798f07282c405ced8ef1b5276d3d",
    "../day.csv": "801b96c98b70a664e76b14a103c4ee6134aa00a791c515abccb4ecb17f01db15",
    "day-scenes.json": "cb8448d9b0f5af2196e94457c531d8ccbd1a79bb5b5edf49c96eab45c8d22a7e",
}
for file, digest in DIGESTS.items():
    if hashlib.sha256((ROOT / file).read_bytes()).hexdigest() != digest:
        raise ValueError(f"Changed input {file}")
GROUPS, IDS, SRC, REF, W, legacy_fit = daylight_data()
PHOTOS = sum(GROUPS, [])
MASKS = [np.isin(IDS, g) for g in GROUPS]
SCENES = json.loads((ROOT / "day-scenes.json").read_text())
scene = np.array([SCENES[str(int(i))] for i in IDS])
A = rgb2lab(SRC)
B = rgb2lab(REF)
L = A[:, 0] / 100
C = np.hypot(A[:, 1], A[:, 2])
T = np.hypot(B[:, 1], B[:, 2])
H = np.arctan2(A[:, 2], A[:, 1])
VALID = np.minimum(C, T) >= 10
if (len(IDS), VALID.sum()) != (883, 448):
    raise ValueError("Source or hue mask changed")


def circle(v):
    return (v + np.pi) % (2 * np.pi) - np.pi


def smooth(x):
    z = np.clip(x, 0, 1)
    return z * z * (3 - 2 * z)


M = 4 * L * (1 - L)
gate = smooth(C / 10) * smooth(M / 0.32)
ch = np.minimum(C / 30, 1.5)
hx = np.cos(H)
design = [
    np.column_stack([M, M * np.clip((scene[:, 2] - 0.12) / 0.12, -1, 1)]),
    np.column_stack(
        [
            gate,
            gate * (2 * L - 1),
            gate * ch,
            gate * ch * hx,
            gate * ch * np.sin(H),
            gate * np.clip((scene[:, 3] - 0.2) / 0.08, -1, 1),
        ]
    ),
    np.column_stack([gate, gate * hx]),
]
DELTAS = [B[:, 0] - A[:, 0], T - C, circle(np.arctan2(B[:, 2], B[:, 1]) - H)]
CONFIGS = [
    [(2, r) for r in [0.025, 0.08, 0.25, 0.8, 2.5]],
    [(n, r) for n in [5, 6] for r in [0.08, 0.25, 0.8, 2.5, 8]],
    [(2, r) for r in [0.025, 0.08, 0.25, 0.8, 2.5]],
]


def fit(j, cfg, train):
    n, r = cfg
    m = train & VALID if j == 2 else train
    f = design[j][m, :n]
    d = DELTAS[j][m]
    base = W[m]
    w = base
    for _ in range(8):
        q = np.linalg.solve((f.T * w) @ f + r * np.eye(n), (f.T * w) @ d)
        w = base / np.hypot(1, (d - f @ q) / [5, 3, 0.07][j])
    return np.pad(q, (0, design[j].shape[1] - n))


def train_model(exclude=()):
    # Candidate loss is evaluated only on inner validation groups. The outer
    # groups cannot affect either the coefficients or the candidate ranking.
    inside = [g for g in range(len(GROUPS)) if g not in exclude]
    train = np.logical_or.reduce([MASKS[g] for g in inside])
    model = []
    history = []
    for j, candidates in enumerate(CONFIGS):
        ranking = []
        for cfg in candidates:
            scores = []
            for k in inside:
                coeff = fit(j, cfg, train & ~MASKS[k])
                per_photo = []
                for i in GROUPS[k]:
                    m = IDS == i
                    if j == 2:
                        m = m & VALID
                    z = design[j][m] @ coeff
                    z *= smooth(scene[m, 0] / 0.32) * (
                        1 - smooth((scene[m, 0] - 0.64) / 0.26)
                    )
                    contrast = smooth((scene[m, 3] - 0.13) / 0.06)
                    if j == 0:
                        z *= (1 - smooth((scene[m, 2] - 0.20) / 0.12)) * (
                            1
                            - 0.5
                            * (1 - contrast)
                            * (1 - smooth((scene[m, 2] - 0.04) / 0.10))
                        )
                    if j == 1:
                        z *= 0.5 + 0.5 * contrast
                    error = DELTAS[j][m] - z
                    if j == 2:
                        error = circle(error) * 100 / np.pi
                    per_photo.append(np.abs(error).mean())
                scores.append(np.mean(per_photo))
            ranking.append((float(np.mean(scores)), cfg))
        ranking.sort()
        model.append(
            np.mean([fit(j, cfg, train) for loss, cfg in ranking[:3]], 0)
            .round(9)
            .tolist()
        )
        history.append(ranking)
    return model, history


def record(name, raw, mask):
    values = {k: percentage(v) for k, v in raw.items()}
    if not np.isfinite(list(values.values())).all():
        raise ValueError("Invalid metric")
    return dict(
        name=name,
        n=int(mask.sum()),
        hue=int(VALID[mask].sum()),
        raw={k: v.tolist() for k, v in raw.items()},
        percent=values,
    )


def evaluate(exports=None):
    final, log = train_model()
    history = {"full": log}
    jobs = []
    where = []
    outputs = {"source": SRC}
    folds = [("scene", [k]) for k in range(6)] + [
        ("device", [0, 1]),
        ("device", [2, 3, 4, 5]),
    ]

    def enqueue(k, i, **kw):
        m = IDS == i
        jobs.append(dict(pixels=np.rint(SRC[m] * 255).astype(int).tolist(), **kw))
        where.append((k, m))

    for label, excluded in folds:
        model, log = train_model(excluded)
        legacy = (
            legacy_fit(~np.logical_or.reduce([MASKS[g] for g in excluded]), 6)
            .round(9)
            .tolist()
        )
        history[label + str(excluded)] = dict(model=model, ranking=log)
        for k in excluded:
            for i in GROUPS[k]:
                enqueue(
                    "fixed" if label == "scene" else "fixedDevice", i, legacy=legacy
                )
                enqueue(label, i, scene=SCENES[str(i)], model=model)
                if label == "scene":
                    enqueue("refit", i, scene=SCENES[str(i)], model=final, check=True)
    reply = render_jobs(jobs)
    for (key, m), colors in zip(where, reply):
        outputs.setdefault(key, np.full_like(SRC, np.nan))[m] = (
            np.asarray(colors) / 255.0
        )
    if exports:
        outputs["browser"] = extract(exports, IDS)
    labs = {k: rgb2lab(v) for k, v in outputs.items()}
    photos = {}
    for i in PHOTOS:
        m = IDS == i
        photos[i] = record(
            str(i), {k: score(v[m], B[m], VALID[m]) for k, v in labs.items()}, m
        )

    def combine(name, rows, mask):
        return record(
            name, {k: np.mean([row["raw"][k] for row in rows], 0) for k in labs}, mask
        )

    groups = [
        combine(
            "–".join([str(g[0]), str(g[-1])]) if len(g) > 1 else str(g[0]),
            [photos[i] for i in g],
            MASKS[k],
        )
        for k, g in enumerate(GROUPS)
    ]
    devices = [
        combine("GFX100S II", groups[:2], IDS < 20),
        combine("Find X9 Ultra", groups[2:], IDS > 20),
    ]
    total = combine("全部", groups, IDS > 0)
    rows = list(photos.values()) + groups + devices + [total]
    passed = all(
        meets_goal(row["percent"][key]) for row in rows for key in ("scene", "device")
    )
    extra = stress(final, exports)
    passed = passed and all(
        meets_goal(row["percent"][k])
        for k in ("scene", "protect")
        for row in extra["photos"] + extra["groups"] + extra["devices"]
    )
    if exports:
        passed = passed and all(
            meets_goal(row["percent"]["browser"])
            for row in rows + extra["photos"] + extra["groups"] + extra["devices"]
        )
    return dict(
        stress=extra,
        metrics=KEYS,
        hashes=DIGESTS,
        model=final,
        history=history,
        photos=list(photos.values()),
        groups=groups,
        devices=devices,
        total=total,
        passed=passed,
    )


def stress(final, exports):
    # No stress records enter any fit. Use the shipping coefficients for both modes.
    data = np.loadtxt(ROOT / "day-extra.csv", delimiter=",", skiprows=1, dtype=int)
    scenes = json.loads((ROOT / "day-extra.json").read_text())
    groups = [[1, 2, 3], [7, 8, 9], [10, 11], [12, 13], [28]]
    photos = sum(groups, [])
    x = data[:, 1:4]
    truth = rgb2lab(data[:, 4:] / 255.0)
    valid = (
        np.minimum(
            np.linalg.norm(rgb2lab(x / 255.0)[:, 1:], axis=1),
            np.linalg.norm(truth[:, 1:], axis=1),
        )
        >= 10
    )
    if (len(x), valid.sum()) != (1035, 668):
        raise ValueError("Stress set changed")
    fixed = legacy_fit(np.ones(len(IDS)), 6).round(9).tolist()
    jobs = []
    for i in photos:
        px = x[data[:, 0] == i].tolist()
        jobs.extend(
            [
                dict(pixels=px, legacy=fixed),
                dict(pixels=px, scene=scenes[str(i)], model=final, check=True),
                dict(pixels=px, scene=scenes[str(i)], model=final, protect=True),
            ]
        )
    results = render_jobs(jobs)

    def metrics(name, n, hue, raw):
        if not np.isfinite(list(raw.values())).all():
            raise ValueError("Invalid stress result")
        return dict(
            name=name,
            n=n,
            hue=hue,
            raw={k: v.tolist() for k, v in raw.items()},
            percent={k: percentage(v) for k, v in raw.items()},
        )

    rendered = extract(exports, data[:, 0]) if exports else None
    rows = {}
    for j, i in enumerate(photos):
        m = data[:, 0] == i
        tests = [x[m], results[j * 3], results[j * 3 + 1], results[j * 3 + 2]]
        raw = {
            key: score(rgb2lab(np.asarray(src) / 255.0), truth[m], valid[m])
            for key, src in zip(("source", "fixed", "scene", "protect"), tests)
        }
        if exports:
            raw["browser"] = score(rgb2lab(rendered[m]), truth[m], valid[m])
        rows[i] = metrics(str(i), int(m.sum()), int(valid[m].sum()), raw)

    def combine(name, parts):
        return metrics(
            name,
            sum(p["n"] for p in parts),
            sum(p["hue"] for p in parts),
            {
                key: np.mean([p["raw"][key] for p in parts], 0)
                for key in parts[0]["raw"]
            },
        )

    folds = [combine(" / ".join(map(str, g)), [rows[i] for i in g]) for g in groups]
    return dict(
        photos=list(rows.values()),
        groups=folds,
        devices=[combine("富士人像", folds[:4]), combine("手机近景", folds[4:])],
    )


def render_jobs(jobs):
    reply = json.loads(
        subprocess.run(
            ["node", str(ROOT / "daylight.cjs")],
            input=json.dumps(jobs).encode(),
            stdout=subprocess.PIPE,
            check=True,
        ).stdout
    )
    if len(reply) != len(jobs):
        raise ValueError("Missing render")
    return reply


def extract(directory, ids):
    import cv2

    loc = np.array(json.loads((ROOT / "day-locations.json").read_text()))
    loc = loc[np.isin(loc[:, 0], ids)]
    if np.array_equal(ids, IDS):
        loc = np.vstack([loc[loc[:, 0] < 20], loc[loc[:, 0] > 20]])
    if not np.array_equal(loc[:, 0], ids):
        raise ValueError("Unexpected crop order")
    out = np.empty((len(loc), 3))
    for i in np.unique(ids):
        image = cv2.imread(str(directory / f"{int(i)}.png"), cv2.IMREAD_COLOR)
        if image is None:
            raise ValueError(f"Missing sRGB image {i}")
        h, w = image.shape[:2]
        ratio = w / 225.0
        small = cv2.resize(
            image, (768, round(768 * h / w)), interpolation=cv2.INTER_AREA
        )
        for j in np.flatnonzero(ids == i):
            _, x, y, r = loc[j]
            if r:
                patch = image[
                    round((y - r) * ratio) : round((y + r) * ratio),
                    round((x - r) * ratio) : round((x + r) * ratio),
                ]
            else:
                patch = small[y - 8 : y + 9, x - 8 : x + 9]
            out[j] = np.rint(np.median(patch.reshape(-1, 3), axis=0))[::-1]
    return out / 255.0


def regression(r):
    failures = []
    for key, baseline in [("scene", "fixed"), ("device", "fixedDevice")]:
        for item in r["devices"] + [r["total"]]:
            for name, v, before in zip(
                KEYS, item["percent"][key], item["percent"][baseline]
            ):
                if v >= before:
                    failures.append(
                        f"{item['name']} / {key} / {name} exceeds fixed LUT"
                    )
    for p in r["groups"]:
        if p["percent"]["scene"][0] > p["percent"]["fixed"][0] + 0.4:
            failures.append(p["name"] + " DE00 regression")
    for p in r["stress"]["devices"]:
        if p["percent"]["protect"][0] >= p["percent"]["source"][0]:
            failures.append(p["name"] + " protection regression")
    for p in r["photos"] + r["stress"]["photos"]:
        if "browser" in p["percent"]:
            mode = "protect" if "protect" in p["percent"] else "scene"
            if abs(p["percent"]["browser"][0] - p["percent"][mode][0]) > 0.65:
                failures.append(p["name"] + " export diverged")
    return failures


def save(r, out):
    out.mkdir(parents=True, exist_ok=True)
    (out / "daylight.json").write_text(
        json.dumps(r, ensure_ascii=False, allow_nan=False, indent=2)
    )
    with (out / "daylight.csv").open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "suite",
                "level",
                "name",
                "mode",
                "n",
                "hue_n",
                *KEYS,
                *[key + "_pct" for key in KEYS],
            ]
        )
        for suite, report in [("day", r), ("stress", r["stress"])]:
            for level in ("photos", "groups", "devices", "total"):
                for p in (
                    [report[level]]
                    if level == "total" and level in report
                    else report.get(level, [])
                ):
                    for k, v in p["percent"].items():
                        writer.writerow(
                            [
                                suite,
                                level,
                                p["name"],
                                k,
                                p["n"],
                                p["hue"],
                                *p["raw"][k],
                                *v,
                            ]
                        )
    brief = {k: v for k, v in r.items() if k not in ("history", "model", "hashes")}
    (out / "daylight.html").write_text(
        (ROOT / "daylight.tpl")
        .read_text()
        .replace("__REPORT__", json.dumps(brief, allow_nan=False))
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--goal", action="store_true")
    parser.add_argument("--exports", type=Path, help="measure 20 actual PNG exports")
    parser.add_argument(
        "--inputs", type=Path, help="verify source crops against frozen RGBs"
    )
    parser.add_argument(
        "--fit-only",
        action="store_true",
        help="print refit candidate without changing the app",
    )
    args = parser.parse_args()
    if args.fit_only:
        print(json.dumps(train_model()[0]))
        return 0
    if args.inputs:
        extra = np.loadtxt(ROOT / "day-extra.csv", delimiter=",", skiprows=1)
        for ids, x in [(IDS, SRC), (extra[:, 0], extra[:, 1:4] / 255)]:
            if not np.array_equal(extract(args.inputs, ids), x):
                raise ValueError("Source pixels changed")
    r = evaluate(args.exports)
    r["regressions"] = regression(r)
    if args.output:
        save(r, args.output)
    for p in r["devices"] + [r["total"]] + r["stress"]["devices"]:
        for key in (
            ["source", "protect", "browser"]
            if "protect" in p["raw"]
            else ["fixed", "scene", "device", "browser"]
        ):
            if key in p["raw"]:
                print(p["name"], key, *[f"{v:.3f}%" for v in p["percent"][key]])
    print(
        "Strict <1%:",
        "PASS" if r["passed"] else "FAIL",
        "| regression:",
        r["regressions"] or "OK",
    )
    return 1 if r["regressions"] else 2 if args.goal and not r["passed"] else 0


if __name__ == "__main__":
    raise SystemExit(main())
