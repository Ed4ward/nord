"""Offline official-gallery regression test. Run python3 research/bench/run.py."""

import argparse, csv, hashlib, json, gzip, subprocess
from pathlib import Path
import numpy as np
from skimage.color import rgb2lab, deltaE_ciede2000

ROOT = Path(__file__).resolve().parent
DIGEST = "1a5a0ef1cae725b056a6a709467cbdd5df13cda365083b08c6aaa9603b4af729"
KEYS = ["de00", "same_L_de00", "abs_L", "abs_C", "hue_deg"]
# Versioned guardrails, not a claim about visual equivalence.
LIMITS = [[6.0, 4.0, 4.80, 4.50, 9.00], [7.55, 4.60, 7.15, 4.10, 6.85]]


def render(rgb, look):
    rgba = np.column_stack([rgb, np.full(len(rgb), 255, dtype=np.uint8)])
    data = subprocess.run(
        ["node", str(ROOT / "render.cjs"), str(look)],
        input=rgba.tobytes(),
        stdout=subprocess.PIPE,
        check=True,
    ).stdout
    return np.frombuffer(data, np.uint8).reshape(rgba.shape)[:, :3]


def score(lab, ref, mask):
    C = lambda v: np.hypot(v[:, 1], v[:, 2])
    hue = lambda v: np.degrees(np.arctan2(v[:, 2], v[:, 1]))
    same = lab.copy()
    same[:, 0] = ref[:, 0]
    return np.array(
        [
            deltaE_ciede2000(lab, ref).mean(),
            deltaE_ciede2000(same, ref).mean(),
            np.abs(lab[:, 0] - ref[:, 0]).mean(),
            np.abs(C(lab) - C(ref)).mean(),
            np.abs((hue(lab[mask]) - hue(ref[mask]) + 180) % 360 - 180).mean(),
        ]
    )


def evaluate(look=8):
    payload = gzip.decompress((ROOT / "patches.csv.gz").read_bytes())
    if hashlib.sha256(payload).hexdigest() != DIGEST:
        raise ValueError("Fixture hash mismatch")
    rows = np.loadtxt(payload.splitlines(), delimiter=",", skiprows=1, dtype=int)
    data = np.repeat(rows[:, :10], rows[:, 10], axis=0)
    ids = data[:, 0]
    src, old, target = np.hsplit(data[:, 1:].astype(np.uint8), 3)
    cand = render(src, look)
    a, b, c, t = [rgb2lab(p / 255.0) for p in [src, old, cand, target]]
    # Fix eligibility to the original audit. A new LUT cannot exclude hard colours.
    eligible = np.minimum.reduce([np.hypot(q[:, 1], q[:, 2]) for q in (a, b, t)]) >= 10
    reports = []
    fail = []
    for item in json.loads((ROOT / "sources.json").read_text()):
        i = item["id"]
        m = ids == i
        before, after = [score(q[m], t[m], eligible[m]) for q in [b, c]]
        if not np.isfinite([before, after]).all():
            raise ValueError("Missing or invalid result")
        if after[0] > before[0] + 0.50:
            fail.append(f"photo {i} DE00 increased by >0.50")
        order = np.argsort(deltaE_ciede2000(b[m], t[m]), kind="stable")
        picks = np.flatnonzero(m)[
            order[np.rint(np.arange(1, 10, 2) * (len(order) - 1) / 10).astype(int)]
        ]
        reports.append(
            dict(
                **item,
                colors=[
                    ["#" + bytes(z[j]).hex() for z in [old, cand, target]]
                    for j in picks
                ],
                n=int(m.sum()),
                n_hue=int(eligible[m].sum()),
                old=before.tolist(),
                new=after.tolist(),
            )
        )
    groups = []
    for j, group in enumerate((reports[:8], reports[8:])):
        counts = sum(s["n"] for s in group), sum(s["n_hue"] for s in group)
        if counts != [(9592, 3294), (54971, 9533)][j]:
            raise ValueError("Sample set changed")
        before, after = [
            np.mean([s[key] for s in group], axis=0) for key in ("old", "new")
        ]
        for key, v, cap in zip(KEYS, after, LIMITS[j]):
            if v > cap:
                fail.append(f"group {j} {key} {v:.4f} > {cap}")
        groups.append(
            dict(
                n=counts[0],
                n_hue=counts[1],
                old=before.tolist(),
                new=after.tolist(),
                wins=sum(r["new"][0] < r["old"][0] for r in group),
            )
        )
    return dict(
        look=look,
        sha256=DIGEST,
        metrics=KEYS,
        photos=reports,
        groups=groups,
        limits=LIMITS,
        errors=fail,
    )


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument(
        "--baseline",
        action="store_true",
        help="Negative control: old FFF should fail the improved limits",
    )
    ap.add_argument("--output", type=Path, help="Directory for JSON and CSV")
    args = ap.parse_args()
    result = evaluate(6 if args.baseline else 8)
    for title, g in zip(["3FR / 8", "FFF / 5"], result["groups"]):
        print(
            title,
            " ".join(
                f"{k} {u:.3f}->{v:.3f}" for k, u, v in zip(KEYS, g["old"], g["new"])
            ),
        )
    for r in result["photos"]:
        regress = [
            f"{k} +{b-a:.3f}"
            for k, a, b in zip(KEYS, r["old"], r["new"])
            if b - a > 0.01
        ]
        if regress:
            print(Path(r["jpeg"]).name, ", ".join(regress))
    if args.output:
        args.output.mkdir(exist_ok=True, parents=True)
        template = (ROOT / "template.html").read_text(encoding="utf-8")
        content = json.dumps(result, ensure_ascii=False, allow_nan=False).replace(
            "<", r"\u003c"
        )
        (args.output / "report.html").write_text(
            template.replace("__RESULTS__", content), encoding="utf-8"
        )
        (args.output / "results.json").write_text(
            json.dumps(result, indent=2, ensure_ascii=False) + "\n"
        )
        with (args.output / "scores.csv").open(
            "w", encoding="utf-8-sig", newline=""
        ) as f:
            wr = csv.writer(f)
            wr.writerow(
                ["photo", "patches", "hue_patches"]
                + [p + "_" + k for p in ("old", "new") for k in KEYS]
                + ["source"]
            )
            for r in result["photos"]:
                wr.writerow(
                    [
                        Path(r["jpeg"]).name,
                        r["n"],
                        r["n_hue"],
                        *r["old"],
                        *r["new"],
                        r["jpeg"],
                    ]
                )
    if result["errors"]:
        raise SystemExit("FAIL: " + ", ".join(result["errors"]))
    print("PASS")


if __name__ == "__main__":
    main()
