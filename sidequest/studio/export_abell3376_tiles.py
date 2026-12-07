"""Render a saved Lightfield grade at native VIS sampling and write Deep Zoom tiles."""

import argparse
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import subprocess

import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt, gaussian_filter, map_coordinates


ROOT = Path("sidequest/.work")
STUDIO = ROOT / "studio/abell-3376"
WIDE = ROOT / "abell-3376-double-relic"
CHUNK = 64
TILE = 512
OVERLAP = 1


def studio_data(cleanup):
    meta = json.loads((STUDIO / "observation.json").read_text())
    width, height = meta["parent_pixels"]
    layers = np.empty((7, height, width), np.float32)
    step = meta["stripRows"]
    for y in range(0, height, step):
        count = min(step, height - y)
        data = np.memmap(
            STUDIO / "strips" / f"{y}.f32",
            dtype="<f4",
            mode="r",
            shape=(count, width, 7),
        )
        layers[:, y : y + count] = data.transpose(2, 0, 1)
    blend = np.zeros((height, width), np.float32)
    if cleanup:
        path = STUDIO / "optical-repair-8k.bin"
        patch = np.fromfile(
            path, dtype=[("index", "<u4"), ("lum", "<f4"), ("detail", "<f4")]
        )
        mask = np.zeros((height, width), dtype=bool)
        mask.ravel()[patch["index"]] = True
        layers[3].ravel()[patch["index"]] = patch["lum"]
        blend = np.minimum(distance_transform_edt(mask), 4).astype(np.float32) / 4
    for i in range(len(layers)):
        layers[i][~np.isfinite(layers[i])] = 0
    return layers, blend


def render(grade_file, raw):
    config = json.loads(grade_file.read_text())
    if config.get("target") != "abell-3376" or config.get("version") != 1:
        raise ValueError("Choose an Abell 3376 Tile Grade saved by Lightfield.")
    native = np.load(WIDE / "native-vis.npy", mmap_mode="r")[::-1]
    height, width = native.shape
    if (width, height) != (27360, 15390):
        raise ValueError("Unexpected dimensions for the registered native VIS plane.")
    layers, blend = studio_data(config["cleanup"])
    palette = json.loads((ROOT / "abell-3376-proof/review/palette.json").read_text())
    stats = palette["normalization"]["VIS"]
    ratio = width / layers.shape[2]
    pad = 18
    px = (np.arange(width, dtype=np.float32) + 0.5) / ratio - 0.5
    command = [
        "node",
        str(Path(__file__).with_name("render_tile_grade.mjs")),
        str(grade_file),
        str(raw),
        str(width),
        str(height),
        str(CHUNK),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for y in range(0, height, CHUNK):
            stop = min(y + CHUNK, height)
            top, bottom = max(0, y - pad), min(height, stop + pad)
            ry = (np.arange(top, bottom, dtype=np.float32) + 0.5) / ratio - 0.5
            coords = np.broadcast_arrays(ry[:, None], px[None, :])
            light = np.maximum(native[top:bottom] - stats["floor"], 0) / stats["white"]
            reference = map_coordinates(
                layers[3], coords, order=1, prefilter=False, mode="nearest"
            )
            strength = map_coordinates(
                blend, coords, order=1, prefilter=False, mode="nearest"
            )
            valid = np.isfinite(light)
            light = np.where(
                valid, light * (1 - strength) + reference * strength, reference
            )
            smooth = gaussian_filter(light, 1.12 * ratio)
            data = np.empty((stop - y, width, 7), dtype="<f4")
            take = slice(y - top, stop - top)
            coords = (coords[0][take], coords[1][take])
            for i in (0, 1, 2, 4, 5):
                data[..., i] = map_coordinates(
                    layers[i], coords, order=1, prefilter=False, mode="nearest"
                )
            data[..., 3] = light[take]
            data[..., 6] = (light - smooth)[take]
            process.stdin.write(memoryview(data).cast("B"))
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Lightfield's native compositor failed.")
    if raw.stat().st_size != width * height * 4:
        raise RuntimeError("Unexpected size for the native compositor output.")
    return config, width, height


def write_tile(image, target, col, row):
    x, y = col * TILE, row * TILE
    tile = image.crop(
        (
            max(0, x - OVERLAP),
            max(0, y - OVERLAP),
            min(image.width, x + TILE + OVERLAP),
            min(image.height, y + TILE + OVERLAP),
        )
    )
    # Composite transparency over black for the web tiles.
    rgb = Image.new("RGB", tile.size)
    rgb.paste(tile, mask=tile.getchannel("A"))
    rgb.save(target / f"{col}_{row}.jpg", quality=94, subsampling=0)


def write_pyramid(image, output):
    stem = "abell-3376"
    width, height = image.size
    last = (max(width, height) - 1).bit_length()
    tiles = output / f"{stem}_files"
    with ThreadPoolExecutor(max_workers=8) as pool:
        for level in range(last, -1, -1):
            target = tiles / str(level)
            target.mkdir(parents=True, exist_ok=True)
            tasks = [
                pool.submit(write_tile, image, target, x // TILE, y // TILE)
                for y in range(0, image.height, TILE)
                for x in range(0, image.width, TILE)
            ]
            for task in tasks:
                task.result()
            print(
                f"Tile level {level}: {image.width:,} × {image.height:,}, {len(tasks):,} tiles",
                flush=True,
            )
            if level:
                image = image.resize(
                    ((image.width + 1) // 2, (image.height + 1) // 2),
                    Image.Resampling.BOX,
                )
    (output / f"{stem}.dzi").write_text(
        f'<Image xmlns="http://schemas.microsoft.com/deepzoom/2008" TileSize="{TILE}" '
        f'Overlap="{OVERLAP}" Format="jpg"><Size Width="{width}" Height="{height}"/></Image>\n'
    )


def run(grade, output):
    output.mkdir()
    raw = output / "composite.rgba"
    config, width, height = render(grade, raw)
    data = np.memmap(raw, dtype=np.uint8, mode="r", shape=(height, width, 4))
    image = Image.frombuffer("RGBA", (width, height), data, "raw", "RGBA", 0, 1)
    if config["mirrored"]:
        image = image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    for _ in range(config["turns"] % 4):
        image = image.transpose(Image.Transpose.ROTATE_270)
    shutil.copyfile(WIDE / "frame.wcs", output / "native-frame.wcs")
    shutil.copyfile(grade, output / "lightfield-grade.json")
    image.save(output / "abell-3376-native.png", compress_level=4)
    print("Saved full-resolution PNG", flush=True)
    write_pyramid(image, output)
    raw.unlink()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("grade", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    run(args.grade, args.output)
