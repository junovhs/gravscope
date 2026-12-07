"""Prepare the canonical Lightfield preview from the registered Galactic Center FITS bundle."""
import argparse
import json
from pathlib import Path

from astropy.io import fits
import numpy as np
from scipy.ndimage import gaussian_filter

WIDTH, HEIGHT = 1200, 675
SLUG = "galactic-center-8k"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("bundle", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    folder = args.bundle
    output = args.output
    output.mkdir(parents=True, exist_ok=True)
    manifest = json.loads((folder / "lightfield-project.json").read_text())
    overlays = {p["id"]: p for p in manifest["overlays"]}

    def preview(name):
        native = fits.getdata(folder / name)[::-1]
        h, w = native.shape
        assert h * 5 == HEIGHT * 32 and w * 5 == WIDTH * 32
        # Use the common 32:5 ratio to area-average exact viewport bins.
        from PIL import Image
        return np.asarray(Image.fromarray(native).resize((WIDTH, HEIGHT), Image.Resampling.BOX))

    data = np.zeros((HEIGHT, WIDTH, 9), dtype="<f4")
    data[..., :3] = np.stack([preview(manifest["base"][c]) for c in "rgb"], axis=-1)
    light = data[..., :3] @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    # Express the prebalanced display luminance in the studio's neutral tone coordinates.
    data[..., 3] = 0.105 * np.sinh(np.maximum(0, (light - 0.008) / 0.985) * np.arcsinh(4.1 / 0.105))
    data[..., 6] = data[..., 3] - gaussian_filter(data[..., 3], 1.1)
    # Invert the documented monotonic display stretch for the radio controls' µJy/beam scale.
    radio = preview(overlays["radio"]["file"])
    data[..., 5] = np.where(radio > 0,
                            35 + 105 * np.sinh(radio * np.arcsinh((26000 - 35) / 105)), 0)
    # Feed the calibrated and tapered Chandra display planes into the studio's display ramp.
    # These coordinates reproduce brightness for grading and are not a science flux product.
    xray = sum(weight * preview(overlays[f"xray_{band}"]["file"])
               for weight, band in ((0.23, "soft"), (0.35, "medium"), (0.42, "hard")))
    data[..., 7] = np.where(xray > 0, 1.1e-6 * (1 + np.sinh(xray * np.arcsinh(6 / 1.1))), 0)
    data[..., 8] = xray > 0
    data.tofile(output / "observation.f32")

    metadata = {
        "slug": SLUG, "target": "Milky Way Galactic Center",
        "subtitle": "Central Molecular Zone · 1.50° × 0.85°",
        "width": WIDTH, "height": HEIGHT, "hybrid": True, "xray": True,
        "luminanceLayer": 3, "previewOnly": True,
        "magnetic": overlays["b_field"]["streamlines"],
        "note": "VISTA and Spitzer · MeerKAT 4″ · Chandra 2022 · FIREPLACE 214 µm",
        "source": "https://doi.org/10.48479/fyst-hj47",
        "reference": "https://doi.org/10.26131/IRSA664",
        "referenceLabel": "FIREPLACE dust polarimetry",
        "layers": [
            {"filter": name, "label": detail, "color": color, "channel": channel}
            for name, detail, color, channel in (
                ("Red", "VISTA + Spitzer", "#f38667", 0),
                ("Green", "VISTA + Spitzer", "#bdd79a", 1),
                ("Blue", "VISTA + Spitzer", "#92b6ff", 2),
                ("Luminance", "Infrared starfield", "#f5edcb", 3),
                ("Radio", "MeerKAT 1.284 GHz", "#77a8ff", 5),
                ("X-ray", "Chandra ACIS-I, February–March 2022", "#ff8f4f", 7),
            )
        ],
    }
    (output / "observation.json").write_text(json.dumps(metadata, ensure_ascii=False, indent=2) + "\n")
    settings = {
        "exposure": 0, "sky": 0, "detail": 68, "midtones": 0, "contrast": 0, "highlights": 58,
        "starCrispness": 54, "color": 110, "radioGlow": 57, "radioFloor": 35, "radioSpine": 0,
        "xrayRolloff": 0, "xrayCutoff": 0, "magneticOpacity": 82, "magneticThickness": 4.0,
        "magneticTaper": 65, "magneticGlow": 65, "magneticThreshold": 0, "magneticDensity": 100,
        "magneticColorMode": "intensity",
        "magneticColor": "#ffdca8", "magneticIntLow": "#b86b2a", "magneticIntMid": "#ffd28a",
        "magneticIntHigh": "#fff7e6", "magneticAnglePar": "#ffcb74", "magneticAnglePerp": "#e3b5ff",
        "magneticIntensityShading": True, "magneticDashLength": 28,
    }
    layers = [{"mode":"screen", "opacity":value, "maskOpacity":100, "inverted":False}
              for value in (100, 0, 100, 54)]
    layers[0]["mode"] = "normal"
    grade = {"settings":settings,"layers":layers,"layerOrder":[0,3,2],
             "credit":{"schema":"lightfield.credit.v1","target":"Milky Way Galactic Center",
                       "context":"Central Molecular Zone","processing":"Spencer Nunamaker / Gravscope",
                       "dataCredits":["ESO/VISTA","NASA/Spitzer","SARAO/MeerKAT","NASA/Chandra","NASA/SOFIA"],
                       "fieldOfView":"1.50° × 0.85°","orientation":"Galactic north up","year":2026,
                       "layout":{"mode":"corner-bl","showFieldInfo":False,"opacity":0.6,"scale":1}}}
    (output / "starting-grade.json").write_text(json.dumps(grade, ensure_ascii=False, indent=2) + "\n")


if __name__ == "__main__":
    main()
