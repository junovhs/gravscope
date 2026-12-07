"""Build the web assets for the Io · Loki Patera deep dive (docs/deep-dives/io-loki-patera.html).

Usage (from this folder, after reproject.py):  python web_assets.py [path/to/io-loki-patera-web.png]

The final render is the owner's Lightfield export of the bundle.py project (1,600 x 1,600, credit bar burned
in). Every viewer layer shares its 2.5 km/px orthographic grid, so layers stack pixel for pixel:

- fused.webp      the final render; only the credit-bar rows (y >= 1512, dark night side) are filled from
                  the visible layer so the viewer can draw its own credit.
- visible.webp    the final render with the JIRAM contribution removed: inside the thermal footprint
                  (M > 0.008 W m-2 sr-1, dilated 3 px) pixels come from the JunoCam-only optical mapped through
                  a per-channel tone curve fitted to the final render everywhere else (fit RMS printed).
- thermal.webp    the cleaned JIRAM M band alone on black, through the same log magma ramp as the proof.
- thermal-linear.webp  the same radiance on a linear grey scale, 0-1 W m-2 sr-1 (brighter clips to white).
- swath.png       outline and faint fill of the JIRAM M-band footprint (RGBA).
- radiance.png    16-bit log10 radiance for the hover readout: R = high byte, G = low byte of
                  (log10 M + 2.5) / 3.1 * 65535, B = 255 where JIRAM sampled (PNG, lossless).
Process figures: raw JunoCam framelet strip, raw JIRAM contact sheet, cleaning before/after, swath build,
RED-clip map. Downloads carry embedded XMP/EXIF/PNG text metadata.
"""
import json, sys, pathlib, datetime, shutil, io
import numpy as np
from PIL import Image, ImageDraw, ImageFont, PngImagePlugin
from scipy import ndimage as nd
import proof as P, bundle as B, geometry as G, jiram_clean

HERE = pathlib.Path(__file__).resolve().parent
ROOT = HERE.parents[2]
OUT = ROOT / "docs" / "deep-dives" / "assets" / "io-loki-patera"
FINAL = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else pathlib.Path.home() / "Downloads" / "io-loki-patera-web.png")
CREDIT_ROW = 1512
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

TITLE = "Io · Loki Patera · Juno Perijove 58"
DESC = ("Jupiter's moon Io on 2024-02-03 (Juno Perijove 58), half lit at 94° phase. JunoCam visible colour "
        "(JNCR_2024034_58C00029) fused with JIRAM 4.78 µm thermal emission (12 cleaned frames, 17:50:36-17:56:12 UTC) "
        "on one SPICE-registered orthographic grid, 2.5 km/px, centred 9.9°N 334.7°W. Loki Patera glows at centre right; "
        "JIRAM covers one diagonal swath (~13% of the disc). The night side is lit by Jupiter.")
CREDIT = ("Data: NASA/JPL-Caltech/SwRI/MSSS (JunoCam), ASI/INAF (JIRAM). Processing: Spencer Nunamaker / Gravscope. "
          "Display processing; JunoCam resampled ~3x on the grid, no detail added.")
ARTIST = "Spencer Nunamaker / Gravscope"
SOURCE = "https://junovhs.github.io/gravscope/deep-dives/io-loki-patera.html"


def font(size):
    return ImageFont.truetype(FONT, size)


def u8(a):
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))


def xmp():
    now = datetime.date.today().isoformat()
    return f"""<?xpacket begin="﻿" id="W5M0MpCehiHzreSzNTczkc9d"?>
<x:xmpmeta xmlns:x="adobe:ns:meta/"><rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">
<rdf:Description rdf:about="" xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:photoshop="http://ns.adobe.com/photoshop/1.0/"
 xmlns:xmpRights="http://ns.adobe.com/xap/1.0/rights/" xmlns:Iptc4xmpCore="http://iptc.org/std/Iptc4xmpCore/1.0/xmlns/">
<dc:title><rdf:Alt><rdf:li xml:lang="x-default">{TITLE}</rdf:li></rdf:Alt></dc:title>
<dc:description><rdf:Alt><rdf:li xml:lang="x-default">{DESC}</rdf:li></rdf:Alt></dc:description>
<dc:creator><rdf:Seq><rdf:li>{ARTIST}</rdf:li></rdf:Seq></dc:creator>
<dc:rights><rdf:Alt><rdf:li xml:lang="x-default">{CREDIT}</rdf:li></rdf:Alt></dc:rights>
<dc:subject><rdf:Bag><rdf:li>Io</rdf:li><rdf:li>Loki Patera</rdf:li><rdf:li>Juno</rdf:li><rdf:li>JunoCam</rdf:li><rdf:li>JIRAM</rdf:li><rdf:li>Perijove 58</rdf:li><rdf:li>volcano</rdf:li></rdf:Bag></dc:subject>
<photoshop:Credit>{CREDIT}</photoshop:Credit><photoshop:Source>{SOURCE}</photoshop:Source>
<photoshop:DateCreated>2024-02-03</photoshop:DateCreated><xmpRights:WebStatement>{SOURCE}</xmpRights:WebStatement>
<Iptc4xmpCore:Location>Io (Jupiter I)</Iptc4xmpCore:Location>
</rdf:Description></rdf:RDF></x:xmpmeta>
<?xpacket end="w"?>""".replace("{now}", now)


def ascii(t):
    return t.replace("·", "-").replace("°", " deg").replace("µ", "u").replace("’", "'").encode("ascii", "replace").decode()


def exif():
    e = Image.Exif()
    e[0x010E] = ascii(f"{TITLE}. {DESC}")          # ImageDescription
    e[0x013B] = ARTIST                       # Artist
    e[0x8298] = ascii(CREDIT)                       # Copyright
    e[0x0131] = "Gravscope sidequest/scout/io-pj58 (bundle.py + Lightfield)"
    e[0x0132] = "2026:12:06 00:00:00"
    return e


def png_info():
    pi = PngImagePlugin.PngInfo()
    for k, v in [("Title", TITLE), ("Author", ARTIST), ("Description", DESC), ("Copyright", CREDIT),
                 ("Source", SOURCE), ("Creation Time", "2026-12-06"),
                 ("Software", "Gravscope sidequest/scout/io-pj58 (bundle.py + Lightfield)")]:
        pi.add_itxt(k, v)
    pi.add_itxt("XML:com.adobe.xmp", xmp())
    return pi


def tone_curve(opt, final, fit):
    """Per-channel 1,024-bin median-free mean curve: final ~ curve(optical)."""
    pred = np.zeros_like(final)
    rms = []
    for c in range(3):
        x, y = opt[..., c][fit], final[..., c][fit]
        b = np.clip((x * 1023).astype(int), 0, 1023)
        s, n = np.bincount(b, y, 1024), np.bincount(b, None, 1024)
        lut = np.where(n > 0, s / np.maximum(n, 1), np.nan)
        i = np.arange(1024); ok = ~np.isnan(lut)
        lut = np.interp(i, i[ok], lut[ok])
        pred[..., c] = lut[np.clip((opt[..., c] * 1023).astype(int), 0, 1023)]
        rms.append(float(np.sqrt(((pred[..., c] - final[..., c])[fit] ** 2).mean())))
    return pred, rms


def swath_png(cov):
    edge = cov ^ nd.binary_erosion(cov, iterations=2)
    rgba = np.zeros(cov.shape + (4,), np.uint8)
    rgba[cov] = (120, 190, 255, 34)
    rgba[edge] = (150, 210, 255, 235)
    return Image.fromarray(rgba, "RGBA")


def radiance_png(M, cov):
    idx = np.clip((np.log10(np.clip(np.nan_to_num(M), 10 ** -2.5, None)) + 2.5) / 3.1, 0, 1)
    v = np.round(idx * 65535).astype(np.uint32)
    rgb = np.zeros(M.shape + (3,), np.uint8)
    rgb[..., 0] = (v >> 8) * cov; rgb[..., 1] = (v & 255) * cov; rgb[..., 2] = 255 * cov
    return Image.fromarray(rgb)


def label(img, text, xy=(10, 8), size=15, fill=(235, 238, 245)):
    dr = ImageDraw.Draw(img)
    dr.text(xy, text, font=font(size), fill=fill, stroke_width=3, stroke_fill=(0, 0, 0))


def raw_junocam():
    """Raw RDR framelet strip (BLUE/GREEN/RED framelets stacked down the strip as the spacecraft spins)."""
    lbl = (P.WORK / "junocam" / "JNCR_2024034_58C00029_V01.LBL").read_text()
    a = np.fromfile(P.WORK / "junocam" / "JNCR_2024034_58C00029_V01.IMG", ">u2")
    a = a.reshape(6144, 1648).astype(np.float32)
    lo, hi, c0, c1 = 600, 3200, 700, 1300      # Io's framelets in this strip (checked by eye on the 1/4 preview)
    s = np.clip(np.arcsinh(a[lo:hi, c0:c1] / 60) / np.arcsinh(2500 / 60), 0, 1)
    im = u8(s).resize(((c1 - c0) // 2, (hi - lo) // 2), Image.LANCZOS).convert("RGB")
    return im, (int(lo), int(hi), int(c0), int(c1))


def jiram_sheet():
    files = [f for f in G.jiram_files() if f.name in set(P_used())]
    tiles = []
    for f in files:
        raw = G.jiram_bands(f)["M"]
        t = np.clip((np.log10(np.clip(raw, 1e-3, None)) + 2.6) / 3.0, 0, 1)
        im = u8(t).convert("RGB").resize((432, 128), Image.NEAREST)
        label(im, G.jiram_time(f)[11:19] + " UTC", size=13)
        tiles.append(im)
    W, H = 432, 128
    sheet = Image.new("RGB", (3 * W + 2 * 6, 4 * H + 3 * 6), (14, 16, 22))
    for i, t in enumerate(tiles):
        sheet.paste(t, ((i % 3) * (W + 6), (i // 3) * (H + 6)))
    return sheet


def P_used():
    return json.loads((P.WORK / "grid.json").read_text())["jiram_frames_used"]["M"]


def cleaning_figure():
    """Loki frame 17:54:43 and stray-light frame 17:55:43: raw vs cleaned, hard linear stretch to show artefacts."""
    out = []
    for stamp, title, vmax in [("175443", "Loki frame, 17:54:40", 0.06), ("175543", "Stray-light frame, 17:55:41", 0.06)]:
        f = next(x for x in G.jiram_files() if stamp in x.name)
        raw = G.jiram_bands(f)["M"]
        cln, _ = jiram_clean.clean(raw)
        pair = []
        for name, a in [("raw", raw), ("cleaned", cln)]:
            v = np.clip(np.nan_to_num(a, nan=-1) / vmax, 0, 1)
            rgb = np.stack([v, v, v], -1)
            rgb[np.isnan(a)] = (0.05, 0.12, 0.25)
            im = u8(rgb).resize((432 * 2, 128 * 2), Image.NEAREST)
            label(im, f"{title} · {name}", size=16)
            pair.append(im)
        out.append(pair)
    W, H = 864, 256
    fig = Image.new("RGB", (2 * W + 8, 2 * H + 8), (14, 16, 22))
    for r, pair in enumerate(out):
        for c, im in enumerate(pair):
            fig.paste(im, (c * (W + 8), r * (H + 8)))
    return fig


def swath_build(d, base):
    src = d["srcM"]
    used = P_used()
    names = [p.name for p in G.jiram_files()]
    idx = sorted(set(int(v) for v in np.unique(src) if v >= 0))
    cmap = [np.array(c) / 255 for c in [(255, 99, 72), (255, 159, 67), (254, 202, 87), (29, 209, 161), (72, 219, 251),
                                         (84, 160, 255), (95, 39, 205), (243, 104, 224), (255, 107, 107), (200, 214, 229),
                                         (16, 172, 132), (238, 82, 83)]]
    img = base * 0.55
    for k, v in enumerate(idx):
        m = src == v
        img[m] = 0.45 * img[m] + 0.55 * cmap[k % len(cmap)]
    im = u8(img)
    dr = ImageDraw.Draw(im)
    for k, v in enumerate(idx):
        ys, xs = np.nonzero(src == v)
        t = G.jiram_time(G.jiram_files()[v])[11:19] if v < len(names) else "?"
        dr.text((int(xs.mean()) + 30, int(ys.mean()) - 30), t, font=font(26), fill=tuple(int(255 * c) for c in cmap[k % len(cmap)]),
                stroke_width=4, stroke_fill=(0, 0, 0))
    return im


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "process").mkdir(exist_ok=True)
    d = dict(np.load(P.WORK / "grid.npz"))
    final = np.asarray(Image.open(FINAL).convert("RGB")).astype(np.float32) / 255
    assert final.shape[:2] == (1600, 1600), final.shape
    opt, _ = B.despike_single_channel(P.optical(d))
    M = d["M"]; cov = np.isfinite(M); Mz = np.nan_to_num(M)
    heat = nd.binary_dilation(Mz > 0.008, iterations=3)
    fit = ~heat; fit[CREDIT_ROW - 8:] = False
    pred, rms = tone_curve(opt, final, fit)
    w = np.clip(nd.gaussian_filter(heat.astype(np.float32), 1.2) * 1.6, 0, 1)[..., None]
    visible = final * (1 - w) + pred * w
    visible[CREDIT_ROW:] = pred[CREDIT_ROW:]
    fused = final.copy(); fused[CREDIT_ROW:] = pred[CREDIT_ROW:]
    u8(fused).save(OUT / "fused.webp", quality=92, method=6)
    u8(visible).save(OUT / "visible.webp", quality=92, method=6)
    heat_rgb = P.ramp(P.thermal_t(M)) * cov[..., None]
    u8(heat_rgb).save(OUT / "thermal.webp", quality=95, method=6)
    lin = np.clip(Mz / 1.0, 0, 1)
    u8(np.stack([lin] * 3, -1)).save(OUT / "thermal-linear.webp", quality=95, method=6)
    swath_png(cov).save(OUT / "swath.png", optimize=True)
    radiance_png(M, cov).save(OUT / "radiance.png", optimize=True)
    u8(fused).resize((1200, 1200), Image.LANCZOS).save(OUT / "og-1200.jpg", quality=88)
    u8(fused).resize((800, 800), Image.LANCZOS).save(OUT / "card-800.webp", quality=88)

    # downloads with metadata
    src = Image.open(FINAL).convert("RGB")
    src.save(OUT / "io-loki-patera-1600.png", pnginfo=png_info(), optimize=True)
    src.save(OUT / "io-loki-patera-1600.jpg", quality=94, exif=exif(), xmp=xmp().encode())

    # process figures
    strip, rows = raw_junocam()
    strip.save(OUT / "process" / "junocam-raw-strip.webp", quality=88)
    jiram_sheet().save(OUT / "process" / "jiram-raw-frames.webp", quality=90)
    cleaning_figure().save(OUT / "process" / "jiram-cleaning.webp", quality=90)
    swath_build(d, visible.copy()).resize((1000, 1000), Image.LANCZOS).save(OUT / "process" / "swath-build.webp", quality=88)
    clip = visible * 0.6
    clip[d["Rrec"]] = 0.4 * clip[d["Rrec"]] + 0.6 * np.array([0.2, 0.85, 1.0])
    u8(clip).resize((1000, 1000), Image.LANCZOS).save(OUT / "process" / "red-clip-map.webp", quality=88)
    shutil.copy(HERE / "phase1-proof.webp", OUT / "process" / "phase1-proof.webp")
    shutil.copy(HERE / "loki-closeup.webp", OUT / "process" / "loki-closeup.webp")
    shutil.copy(HERE / "receipt.json", OUT / "receipt.json")

    meta = json.loads((P.WORK / "grid.json").read_text())
    info = dict(
        final_render=str(FINAL.name), grid=dict(size=1600, km_per_px=2.5, center_lat=meta["center_lat_deg"],
                                                center_lon_w=meta["center_lon_w_deg"], radius_km_for_lonlat=1821.5),
        visible_layer=dict(method="final render outside JIRAM footprint; inside, JunoCam-only optical through per-channel tone curve fitted to the final",
                           footprint_rule="M > 0.008 W m-2 sr-1 dilated 3 px", footprint_px=int(heat.sum()), fit_rms_rgb=rms),
        credit_rows_replaced_from=CREDIT_ROW,
        radiance_png=dict(encoding="R=hi byte, G=lo byte of round((log10 M + 2.5)/3.1*65535); B=255 where sampled", log10_range=[-2.5, 0.6]),
        thermal_ramp=dict(log10_range=[P.LOG_LO, P.LOG_HI], rollin=0.25),
        junocam_raw_rows=rows,
        jiram_coverage_fraction_of_disk=float(cov.sum() / d["ondisk"].sum()),
    )
    (OUT / "web-assets.json").write_text(json.dumps(info, indent=1))
    print(json.dumps(info, indent=1))


if __name__ == "__main__":
    main()
