"""SPICE geometry for the PJ58 Io pass: Io ellipsoid ray casting, JunoCam pushframe and JIRAM imager cameras.

JunoCam uses the NAIF IK camera model (distortion, 61.88 ms start bias, +1 ms interframe delta).
JIRAM uses the FK band frames with the despin mirror at rest (the LOG products record motor start
position ~0 deg for every frame). Its pointing correction is three global numbers solved in
register.py; nothing here warps pixels.
"""
import pathlib, re
import numpy as np
import spiceypy as sp

ROOT = pathlib.Path(__file__).resolve().parents[2] / ".work" / "io-pj58"
KERNELS = ["naif0012.tls", "pck00011.tpc", "JNO_SCLKSCET.00213.tsc", "juno_v12.tf", "juno_jiram_v02.ti",
           "juno_junocam_v03.ti", "de440s.bsp", "jup388s.bsp", "spk_rec_240118_240221_240226.bsp",
           "juno_struct_v04.bsp", "juno_sc_rec_240202_240204_v01.bc"]
for k in KERNELS:
    sp.furnsh(str(ROOT / "kernels" / k))
RAD = np.array(sp.bodvrd("IO", "RADII", 3)[1])
JIRAM_IFOV = 0.000237767   # rad, INS-61412_IFOV


def io_state(et):
    """Juno->Io vector in J2000 (LT+S) and the J2000->IAU_IO rotation at the light-time-corrected epoch."""
    p, lt = sp.spkpos("IO", et, "J2000", "LT+S", "JUNO")
    return np.array(p), np.array(sp.pxform("J2000", "IAU_IO", et - lt)), lt


def intersect(dirs_j2000, et):
    """Cast J2000 unit rays from Juno onto the Io ellipsoid. Returns hit mask and IAU_IO surface points."""
    p, R, _ = io_state(et)
    o = -(R @ p)
    d = dirs_j2000 @ R.T
    os_, ds = o / RAD, d / RAD
    a = (ds * ds).sum(-1); b = 2 * (ds * os_).sum(-1); c = (os_ * os_).sum() - 1
    disc = b * b - 4 * a * c
    hit = disc > 0
    t = np.where(hit, (-b - np.sqrt(np.where(hit, disc, 0))) / (2 * a), np.nan)
    return hit, o + t[..., None] * d


def sun_dir(et):
    _, _, lt = io_state(et)
    s, _ = sp.spkpos("SUN", et - lt, "IAU_IO", "LT+S", "IO")
    return np.array(s) / np.linalg.norm(s)


def latlon(P):
    """Planetocentric latitude and west longitude (degrees) of IAU_IO points."""
    lat = np.degrees(np.arctan2(P[..., 2], np.hypot(P[..., 0], P[..., 1])))
    return lat, (-np.degrees(np.arctan2(P[..., 1], P[..., 0]))) % 360


# ---------------------------------------------------------------- JIRAM
def jiram_files():
    return sorted((ROOT / "jiram").glob("JIR_IMG_RDR_*.IMG"))


def jiram_time(path):
    lbl = pathlib.Path(str(path).replace(".IMG", ".LBL")).read_text()
    return re.search(r"START_TIME\s*=\s*(\S+)", lbl).group(1)


def jiram_bands(path):
    a = np.fromfile(path, "<f4").reshape(256, 432)   # W m-2 sr-1; lines 0-127 L band, 128-255 M band
    return {"L": a[:128], "M": a[128:]}


JIRAM_FRAME = {"L": "JUNO_JIRAM_I_LBAND", "M": "JUNO_JIRAM_I_MBAND"}
JIRAM_SIGN = (-1, -1)   # detector line/sample vs frame X/Y; selected in register.py by limb correlation


def jiram_dirs(et, band, fit, step=1):
    """J2000 unit rays for every JIRAM band pixel. fit = (dt attitude s, line offset px, sample offset px)."""
    dt, x0, y0 = fit
    l, s = np.mgrid[0:128:step, 0:432:step].astype(float)
    x = (l - 63.5 + x0) * JIRAM_IFOV * JIRAM_SIGN[0]
    y = (s - 215.5 + y0) * JIRAM_IFOV * JIRAM_SIGN[1]
    v = np.stack([x, y, np.ones_like(x)], -1)
    v /= np.linalg.norm(v, axis=-1, keepdims=True)
    return v @ np.array(sp.pxform(JIRAM_FRAME[band], "J2000", et + dt)).T


def jiram_project(P, et, band, fit):
    """IAU_IO points -> fractional JIRAM (line, sample) within the band, plus visibility."""
    dt, x0, y0 = fit
    p, R, _ = io_state(et)
    o = -(R @ p)
    vis = (((o - P) * (P / RAD ** 2)).sum(-1) > 0)
    v = ((P - o) @ R) @ np.array(sp.pxform("J2000", JIRAM_FRAME[band], et + dt)).T
    line = v[..., 0] / v[..., 2] / (JIRAM_IFOV * JIRAM_SIGN[0]) + 63.5 - x0
    samp = v[..., 1] / v[..., 2] / (JIRAM_IFOV * JIRAM_SIGN[1]) + 215.5 - y0
    return line, samp, vis & (v[..., 2] > 0)


# ---------------------------------------------------------------- JunoCam
FILTER_ID = {"METHANE": -61504, "BLUE": -61501, "GREEN": -61502, "RED": -61503}


def _ik(code, key):
    return sp.gdpool("INS%d_%s" % (code, key), 0, 1)[0]


class JunoCam:
    def __init__(self, pid):
        lbl = (ROOT / "junocam" / (pid + ".LBL")).read_text()
        g = lambda k: re.search(k + r"\s*=\s*(.+)", lbl).group(1).strip()
        self.pid, self.label = pid, lbl
        self.lines, self.samples = int(g("  LINES")), int(g("LINE_SAMPLES"))
        self.filters = re.findall(r"'(\w+)'", g("FILTER_NAME"))
        self.start = g("START_TIME")
        self.t0 = sp.str2et(self.start) + _ik(-61500, "START_TIME_BIAS")
        self.dt = float(g("INTERFRAME_DELAY").split()[0]) + _ik(-61500, "INTERFRAME_DELTA")
        self.img = np.fromfile(ROOT / "junocam" / (pid + ".IMG"), ">u2").reshape(self.lines, self.samples).astype(np.float32)
        self.nfr = self.lines // (128 * len(self.filters))

    def framelet(self, i, filt):
        r = (i * len(self.filters) + self.filters.index(filt)) * 128
        return self.img[r:r + 128]

    def _model(self, filt):
        c = FILTER_ID[filt]
        return ([_ik(c, k) for k in ("DISTORTION_X", "DISTORTION_Y", "DISTORTION_K1", "DISTORTION_K2")]
                + [_ik(c, "FOCAL_LENGTH") / _ik(c, "PIXEL_SIZE")])

    def frame_et(self, i, tbias=0.0):
        return self.t0 + tbias + i * self.dt

    def pixel_dirs(self, i, filt, tbias=0.0):
        cx, cy, k1, k2, fl = self._model(filt)
        y, x = np.mgrid[0:128, 0:self.samples].astype(float)
        X, Y = x - cx, y - cy
        xd, yd = X.copy(), Y.copy()
        for _ in range(5):
            r2 = xd * xd + yd * yd
            dr = 1 + k1 * r2 + k2 * r2 * r2
            xd, yd = X / dr, Y / dr
        v = np.stack([xd, yd, np.full_like(xd, fl)], -1)
        v /= np.linalg.norm(v, axis=-1, keepdims=True)
        et = self.frame_et(i, tbias)
        return v @ np.array(sp.pxform("JUNO_JUNOCAM", "J2000", et)).T, et

    def project(self, P, i, filt, tbias=0.0):
        cx, cy, k1, k2, fl = self._model(filt)
        et = self.frame_et(i, tbias)
        p, R, _ = io_state(et)
        o = -(R @ p)
        v = ((P - o) @ R) @ np.array(sp.pxform("J2000", "JUNO_JUNOCAM", et)).T
        vis = (((o - P) * (P / RAD ** 2)).sum(-1) > 0) & (v[..., 2] > 0)
        alpha = v[..., 2] / fl
        xc, yc = v[..., 0] / alpha, v[..., 1] / alpha
        r2 = xc * xc + yc * yc
        dr = 1 + k1 * r2 + k2 * r2 * r2
        return xc * dr + cx, yc * dr + cy, vis
