"""Refit NORD models, then evaluate the real JS lookup tables. Run from research/."""

from pathlib import Path
import json
import subprocess
import sys
import numpy as np
from scipy.ndimage import map_coordinates
from skimage.color import rgb2lab, deltaE_ciede2000


def matrix(p):
    m = np.array([[x, y, 1 - x - y] for x, y in p]).T
    return m * np.linalg.solve(m, [0.3127 / 0.329, 1, (1 - 0.3127 - 0.329) / 0.329])


S = matrix([(0.64, 0.33), (0.30, 0.60), (0.15, 0.06)])


def lin(x):
    return np.where(x < 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def enc(x):
    return np.where(
        x < 0.0031308, x * 12.92, 1.055 * np.maximum(x, 0) ** (1 / 2.4) - 0.055
    )


def lookup(tab, vals):
    return np.stack(
        [
            map_coordinates(t, (vals * (len(tab) - 1)).T[::-1], order=1, mode="nearest")
            for t in tab.transpose(3, 0, 1, 2)
        ],
        axis=-1,
    )


def ok(rgb):
    M = np.array(
        [
            [0.41222147, 0.53633254, 0.05144599],
            [0.2119035, 0.68069955, 0.10739696],
            [0.08830246, 0.28171884, 0.6299787],
        ]
    )
    B = np.array(
        [
            [0.21045426, 0.79361779, -0.00407205],
            [1.9779985, -2.4285922, 0.4505937],
            [0.02590404, 0.78277177, -0.80867577],
        ]
    )
    return np.cbrt(lin(rgb) @ M.T) @ B.T


def de(v, b, only=False):
    p = rgb2lab(v)
    q = rgb2lab(b)
    if only:
        p[..., 0] = q[..., 0]
    return deltaE_ciede2000(p, q)


def lut(look, model=None):
    p = subprocess.run(
        ["node", "table.cjs"],
        cwd=Path(__file__).resolve().parent,
        input=json.dumps([look, model]).encode(),
        stdout=subprocess.PIPE,
        check=True,
    )
    return np.frombuffer(p.stdout, dtype=np.float32).reshape(33, 33, 33, 3) / 255


def apply(table, values):
    return np.rint(lookup(table, values) * 255) / 255


old = lut(0)


def score(name, src, target, out, weights=None):
    scores = [
        np.average(de(rgb, target, only), weights=weights)
        for only in (False, True)
        for rgb in (src, apply(old, src), out)
    ]
    print(name, len(src), np.round(scores, 3))
    return scores


def verify(look, model):
    assert np.array_equal(lut(look, model), lut(look)), "Refit differs from index.html"
    print("Profile", look, "matches the shipping LUT")


def daylight_data():
    groups = [[14, 15, 16], [17, 18], [21], [22], [23], [24]]
    s = np.loadtxt(Path(__file__).with_name("day.csv"), delimiter=",", skiprows=1)
    pair = s[:, 0]
    x = s[:, 1:4] / 255
    y = s[:, 4:] / 255
    w = np.zeros(len(x))
    for g in groups:
        for i in g:
            w[pair == i] = 1 / len(g) / np.sum(pair == i)
    X = ok(x)
    Y = ok(y)

    def features(x):
        l, a, b = x.T
        mid = 4 * l * (1 - l)
        return np.stack(
            [
                mid,
                mid * (l - 0.5) * 2,
                a * 10,
                b * 10,
                (a * a + b * b) ** 0.5 * 10,
                mid * mid,
            ],
            axis=1,
        )

    F = features(X)

    def fit(mask, n, fx=F, reg=1):
        res = []
        for j in range(3):
            d = (Y - X)[:, j]
            A = w * mask
            B = A
            f = fx[:, :n]
            for it in range(10):
                c = np.linalg.solve((f.T * B) @ f + np.eye(n) * reg, (f.T * B) @ d)
                B = A / np.hypot(1, (d - f @ c) / [0.025, 0.008, 0.008][j])
            res.append(c)
        return np.array(res).T

    return groups, pair, x, y, w, fit


def daylight():
    groups, pair, x, y, w, fit = daylight_data()
    out = np.empty_like(x)
    for g in groups:
        test = np.isin(pair, g)
        out[test] = apply(lut(5, fit(~test, 6).round(9).tolist()), x[test])
        score(str(g), x[test], y[test], out[test], w[test])
    score("daylight", x, y, out, w)
    for test in (pair < 20, pair > 20):
        predicted = apply(lut(5, fit(~test, 6).round(9).tolist()), x[test])
        score("device holdout", x[test], y[test], predicted, w[test])
    verify(5, fit(np.ones(len(x)), 6).round(9).tolist())
    for look in [7, 6]:
        score("JPEG stress test " + str(look), x, y, apply(lut(look), x), w)


def knot(x, y):
    # robust fit with second-difference penalty on a uniform 33-point grid
    a = x.ravel() * 32
    j = np.minimum(31, a.astype(int))
    k = a - j
    t = y.ravel()
    D = np.diff(np.eye(33), n=2, axis=0)
    z = np.linspace(0, 1, 33)
    for it in range(8):
        w = (1 / len(a)) / np.hypot(1, (t - np.interp(a, np.arange(33), z)) / 0.04)
        w *= np.minimum(
            1, 0.01 * len(a) / np.maximum(1, np.bincount(j, minlength=32)[j])
        )

        def s(u):
            return np.bincount(j, weights=w * u, minlength=33)

        T = s((1 - k) * k)[:-1]
        H = (
            np.diag(s((1 - k) ** 2) + np.roll(s(k * k), 1))
            + np.diag(T, 1)
            + np.diag(T, -1)
        )
        rhs = s(t * (1 - k)) + np.roll(s(t * k), 1)
        A = H + 0.08 * D.T @ D + 0.0001 * np.eye(33)
        z = np.r_[
            0,
            np.linalg.solve(
                A[1:-1, 1:-1], rhs[1:-1] + 0.0001 * np.arange(1, 32) / 32 - A[1:-1, -1]
            ),
            1,
        ]
    return np.maximum.accumulate(z.clip(0, 1))


def render(x, z):
    return np.interp(x, np.linspace(0, 1, 33), z)


def features(lab):
    l, a, b = lab.T
    m = 2 * l - 1
    return np.stack([a, b, m * a, m * b], axis=1)


def fit_color(table, train):
    Fs = []
    Ds = []
    Ws = []
    for x, y in train:
        pred = ok(render(x, table))
        F = features(pred)
        d = (ok(y) - pred)[:, 1:]
        Fs.append(F)
        Ds.append(d)
        Ws.append(np.full(len(x), 1 / len(x)))
    F = np.vstack(Fs)
    d = np.vstack(Ds)
    w = np.concatenate(Ws)
    wt = w
    for _ in range(8):
        coef = np.linalg.solve(
            (F.T * wt) @ F + np.diag([0.002, 0.002, 0.005, 0.005]), (F.T * wt) @ d
        )
        wt = w / np.hypot(1, np.linalg.norm(d - F @ coef, axis=1) / 0.01)
    return coef


# These readers are specific to the listed samples, including crop, orientation and CFA.
def read(i):
    name = f"official{i}.fff" if i < 9 else f"{i}.fff"
    with tf.TiffFile(name) as t:
        p = t.pages[0]
        a = p.pages[1].asarray().astype(float)
        b = p.asarray() / 255.0
        wb = np.array(p.tags["AsShotNeutral"].value).reshape(3, 2)
        if a.shape != b.shape:
            a = np.rot90(a, 3 if p.tags[274].value == 8 else 1)
        return a, b, wb[:, 1] / wb[:, 0]


def mat(i):
    with tf.TiffFile("official%d.fff" % i if i < 9 else str(i - 1) + ".3FR") as f:
        p = f.pages[0]
        m = np.array(p.tags[50722 if i < 9 else 50721].value).reshape(3, 3, 2)
        return m[:, :, 0] / m[:, :, 1]


def samples(i):
    a, b, w = read(i)

    def samp(u):
        return cv2.blur(u, (7, 7))[8:-8:9, 8:-8:9].reshape(-1, 3)

    raw = samp(a) * w / 65535
    y = samp(b)
    m = mat(i) @ S
    m /= m.sum(1)[:, None]
    return raw @ np.linalg.inv(m.T), y, raw


def dataset(i):
    x, y, raw = samples(i)
    # restrict the evaluation to input colours representable by an 8-bit sRGB file
    valid = np.all((x >= 0) & (x <= 1), axis=1)
    return (enc(x[valid]) * 255).round() / 255, y[valid]


def fff():
    pairs = [dataset(i) for i in [*range(9), 6566, 6568]]
    data = pairs[:9] + [tuple(np.vstack([a, b]) for a, b in zip(*pairs[9:]))]
    curves = [knot(x, y) for x, y in data]
    results = []
    for i in range(11):
        train = [p for j, p in enumerate(data) if j != i]
        z = np.median([p for j, p in enumerate(curves) if j != i], axis=0)
        C = fit_color(z, train)
        model = [z.round(7).tolist(), C.round(7).tolist()]
        if i == 10:
            verify(6, model)
            break
        x, y = data[i]
        results.append(score("FFF " + str(i), x, y, apply(lut(6, model), x)))
    print("FFF average", np.round(np.mean(results, axis=0), 3))


def getraw(i):
    name = "%s.3FR" % i
    with tf.TiffFile(name) as f:
        p = f.pages[0]
        r = p.pages[0]
        mosaic = np.memmap(
            name,
            mode="r",
            dtype=f.byteorder + "u2",
            offset=r.dataoffsets[0],
            shape=r.shape,
        )
        left, top = r.tags["DefaultCropOrigin"].value
        width, height = r.tags["DefaultCropSize"].value
        blk, den = r.tags["BlackLevel"].value
        black = blk / den
        wb = np.array(p.tags["AsShotNeutral"].value).reshape(3, 2)
        gains = wb[:, 1] / wb[:, 0]
        M = np.array(p.tags["ColorMatrix1"].value).reshape(3, 3, 2)
        M = M[:, :, 0] / M[:, :, 1] @ S
        M /= M.sum(1)[:, None]
        with open(name, "rb") as ff:
            ff.seek(p.dataoffsets[0])
            jpg = cv2.imdecode(
                np.frombuffer(ff.read(p.databytecounts[0]), np.uint8), cv2.IMREAD_COLOR
            )
            assert jpg is not None
        # 60 px Bayer average and a 20 px JPEG average; 84 px grid. Avoid borders.
        Y, X = np.mgrid[60 : height - 60 : 84, 60 : width - 60 : 84]

        def average(dy, dx):
            roi = mosaic[top + dy : top + height : 2, left + dx : left + width : 2]
            return cv2.blur(roi, (30, 30))[Y // 2, X // 2].astype(float)

        rgb = np.stack(
            [average(0, 0), 0.5 * (average(1, 0) + average(0, 1)), average(1, 1)],
            axis=-1,
        )
        linear = (
            (rgb - black)
            * gains
            / (r.tags["WhiteLevel"].value - black)
            @ np.linalg.inv(M.T)
        )
        cam = (
            cv2.blur(jpg, (20, 20))[
                np.rint(Y * jpg.shape[0] / height).astype(int),
                np.rint(X * jpg.shape[1] / width).astype(int),
                ::-1,
            ]
            / 255.0
        )
        valid = np.all((linear >= 0) & (linear <= 1), axis=-1)
        return (
            (enc(linear[valid]) * 255).round() / 255,
            cam[valid],
            Y[valid] / height,
            X[valid] / width,
        )


def feat(v):
    l, a, b = v.T
    m = 4 * l * (1 - l)
    return np.stack(
        [
            m,
            m * (2 * l - 1),
            a * 10,
            b * 10,
            a * 10 * (2 * l - 1),
            b * 10 * (2 * l - 1),
        ],
        axis=1,
    )


def fit2(x, y):
    z = knot(x, y)
    u = ok(render(x, z))
    d = ok(y) - u
    F = feat(u)
    C = []
    for j in range(3):
        w = np.ones(len(u))
        for _ in range(10):
            wt = F.T * w / len(u)
            c = np.linalg.solve(
                wt @ F + np.diag([0.004, 0.01, 0.01, 0.01, 0.03, 0.03]), wt @ d[:, j]
            )
            w = 1 / np.hypot(1, (d[:, j] - F @ c) / [0.012, 0.006, 0.006][j])
        C.append(c)
    return [z.round(7).tolist(), np.stack(C, axis=1).round(9).tolist()]


def camera():
    x, y, v, u = getraw(6565)
    out = np.empty_like(x)
    quadrant = (v > 0.5) * 2 + (u > 0.5)
    for i in range(4):
        test = quadrant == i
        out[test] = apply(lut(7, fit2(x[~test], y[~test])), x[test])
    score("X2D spatial", x, y, out)
    model = fit2(x, y)
    verify(7, model)
    x, y, _, _ = getraw(6567)
    score("X2D repeat", x, y, apply(lut(7, model), x))


if __name__ == "__main__":
    print(
        "Group, patches, full DE00 (input / natural / fitted), matched-L* DE00 (same order)"
    )
    daylight()
    if "--raw" in sys.argv:
        import cv2
        import tifffile as tf

        camera()
        fff()
