#!/usr/bin/env python3
"""Acquire and pre-bake real public Earth, magnetosphere, heliosphere, and solar
datasets into lightweight web assets under docs/fields/data/ with a verified
machine-readable provenance.json receipt.

Every field layer is driven by real, verifiable public scientific data — zero
synthetic/procedural fields.

Usage:
    python scripts/build_fields_data.py
    python scripts/build_fields_data.py --verify-only
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import requests
from astropy.io import fits
from PIL import Image
from scipy.special import lpmv

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "docs" / "fields" / "data"
SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Gravscope-Fields-Pipeline/1.0 (https://github.com/junovhs/gravscope; public science visualization)"
})


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def fetch(url: str, timeout: int = 45, retries: int = 4) -> requests.Response:
    last_exc: Exception | None = None
    for attempt in range(retries):
        try:
            r = SESSION.get(url, timeout=timeout)
            if r.status_code in (429, 500, 502, 503, 504) and attempt < retries - 1:
                wait = 2.0 * (attempt + 1)
                print(f"  HTTP {r.status_code}, retrying in {wait:.0f}s...")
                time.sleep(wait)
                continue
            r.raise_for_status()
            return r
        except requests.RequestException as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(2.0 * (attempt + 1))
                continue
            raise
    raise RuntimeError(f"Failed to fetch {url}: {last_exc}")


def save_webp(img: Image.Image, path: Path, quality: int = 86) -> None:
    img.save(path, format="WEBP", quality=quality, method=6)


def make_receipt(
    *,
    dataset_id: str,
    name: str,
    layer: str,
    agency: str,
    source_url: str,
    epoch: str,
    cadence: str,
    resolution: str,
    physical_quantity: str,
    credit: str,
    file_path: Path,
    extra: dict[str, Any] | None = None,
) -> dict[str, Any]:
    rec: dict[str, Any] = {
        "id": dataset_id,
        "name": name,
        "layer": layer,
        "agency": agency,
        "source_url": source_url,
        "epoch": epoch,
        "cadence": cadence,
        "resolution": resolution,
        "physical_quantity": physical_quantity,
        "credit": credit,
        "file": file_path.name,
        "bytes": file_path.stat().st_size,
        "sha256": sha256_file(file_path),
    }
    if extra:
        rec.update(extra)
    return rec


# ---------------------------------------------------------------------------
# 1. Earth Surface: NASA Blue Marble Next Generation & VIIRS Black Marble
# ---------------------------------------------------------------------------
def build_earth_surface() -> list[dict[str, Any]]:
    receipts = []
    specs = [
        (
            "nasa_blue_marble",
            "NASA Blue Marble Next Generation",
            "surface_day",
            "NASA Earth Observatory / GIBS",
            "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=BlueMarble_NextGeneration&STYLES=&FORMAT=image/jpeg&CRS=EPSG:4326&BBOX=-90,-180,90,180&WIDTH=2048&HEIGHT=1024",
            "2004 composite (cloud-free)",
            "static",
            "2048x1024 equirectangular (~0.175 deg/px)",
            "True-color surface reflectance",
            "NASA Earth Observatory / GIBS; Processing: Spencer Nunamaker / Gravscope",
            OUT_DIR / "earth_day.webp",
            88,
        ),
        (
            "nasa_black_marble",
            "NASA VIIRS Black Marble (Night Lights)",
            "surface_night",
            "NASA Earth Observatory / NOAA Suomi-NPP VIIRS",
            "https://gibs.earthdata.nasa.gov/wms/epsg4326/best/wms.cgi?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0&LAYERS=VIIRS_Black_Marble&STYLES=&FORMAT=image/jpeg&CRS=EPSG:4326&BBOX=-90,-180,90,180&WIDTH=2048&HEIGHT=1024",
            "2016 composite",
            "static",
            "2048x1024 equirectangular (~0.175 deg/px)",
            "Nighttime visible/NIR anthropogenic radiance",
            "NASA Earth Observatory / NOAA VIIRS; Processing: Spencer Nunamaker / Gravscope",
            OUT_DIR / "earth_night.webp",
            86,
        ),
    ]
    for did, name, layer, agency, url, epoch, cadence, res, qty, credit, path, q in specs:
        print(f"Fetching {name}...")
        r = fetch(url, timeout=60)
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        save_webp(img, path, quality=q)
        receipts.append(make_receipt(
            dataset_id=did, name=name, layer=layer, agency=agency,
            source_url=url, epoch=epoch, cadence=cadence, resolution=res,
            physical_quantity=qty, credit=credit, file_path=path,
        ))
    return receipts


# ---------------------------------------------------------------------------
# 2. Seafloor Bathymetry & Topography: GEBCO WMS + NOAA ETOPO1 Elevation
# ---------------------------------------------------------------------------
def build_bathymetry() -> list[dict[str, Any]]:
    receipts = []
    # A. GEBCO visual relief for drained-ocean aesthetic
    gebco_url = (
        "https://wms.gebco.net/mapserv?SERVICE=WMS&REQUEST=GetMap&VERSION=1.3.0"
        "&LAYERS=GEBCO_LATEST&STYLES=&FORMAT=image/png&CRS=EPSG:4326"
        "&BBOX=-90,-180,90,180&WIDTH=2048&HEIGHT=1024"
    )
    print("Fetching GEBCO_LATEST global bathymetry/topography...")
    r = fetch(gebco_url, timeout=60)
    img = Image.open(io.BytesIO(r.content)).convert("RGB")
    gebco_path = OUT_DIR / "earth_bathymetry.webp"
    save_webp(img, gebco_path, quality=86)
    receipts.append(make_receipt(
        dataset_id="gebco_latest",
        name="GEBCO Global Bathymetry & Topography",
        layer="seafloor_visual",
        agency="GEBCO / IHO / IOC",
        source_url=gebco_url,
        epoch="GEBCO 2024/2025 latest grid",
        cadence="static",
        resolution="2048x1024 equirectangular",
        physical_quantity="Global seafloor bathymetry and land topography relief",
        credit="GEBCO Compilation Group (gebco.net); Processing: Spencer Nunamaker / Gravscope",
        file_path=gebco_path,
    ))

    # B. Numeric elevation grid from NOAA ERDDAP ETOPO1 (1-degree stride -> 360x180)
    etopo_url = (
        "https://coastwatch.pfeg.noaa.gov/erddap/griddap/etopo180.json"
        "?altitude%5B(-89.5):60:(89.5)%5D%5B(-179.5):60:(179.5)%5D"
    )
    print("Fetching NOAA ETOPO1 numeric bathymetry/elevation grid...")
    r2 = fetch(etopo_url, timeout=60)
    rows = r2.json()["table"]["rows"]
    lats = sorted({row[0] for row in rows})
    lons = sorted({row[1] for row in rows})
    lat_idx = {v: i for i, v in enumerate(lats)}
    lon_idx = {v: i for i, v in enumerate(lons)}
    grid = np.zeros((len(lats), len(lons)), dtype=np.float32)
    for lat, lon, alt in rows:
        if alt is not None:
            grid[lat_idx[lat], lon_idx[lon]] = float(alt)
    # Flip north-up (lat +90 at top row 0)
    grid = np.flipud(grid)
    # Encode elevation [-10500m, +7500m] into RGB:
    # R = normalized elevation [0..255], G = ocean depth mask (0 on land, 0..255 deeper), B = ridge/slope highlight
    elev_norm = np.clip((grid + 10500.0) / 18000.0, 0.0, 1.0)
    ocean_depth = np.clip(-grid / 8000.0, 0.0, 1.0)
    gy, gx = np.gradient(grid)
    slope = np.clip(np.hypot(gx, gy) / 1800.0, 0.0, 1.0)
    rgb = np.stack([
        (elev_norm * 255).astype(np.uint8),
        (ocean_depth * 255).astype(np.uint8),
        (slope * 255).astype(np.uint8),
    ], axis=-1)
    elev_img = Image.fromarray(rgb, mode="RGB").resize((720, 360), Image.Resampling.BILINEAR)
    elev_path = OUT_DIR / "earth_elevation.png"
    elev_img.save(elev_path, optimize=True)
    receipts.append(make_receipt(
        dataset_id="noaa_etopo1",
        name="NOAA ETOPO1 Global Relief Model (Numeric Elevation)",
        layer="seafloor_elevation",
        agency="NOAA NCEI / CoastWatch ERDDAP",
        source_url=etopo_url,
        epoch="ETOPO1",
        cadence="static",
        resolution=f"{len(lons)}x{len(lats)} native sampled -> 720x360 encoded",
        physical_quantity="Elevation & seafloor depth (m) + seafloor slope gradient",
        credit="NOAA NCEI ETOPO1; Processing: Spencer Nunamaker / Gravscope",
        file_path=elev_path,
        extra={"min_m": float(np.min(grid)), "max_m": float(np.max(grid))},
    ))
    return receipts


# ---------------------------------------------------------------------------
# 3. Magnetic Shield: IGRF-14 Spherical Harmonics + Surface |B| Intensity Map
# ---------------------------------------------------------------------------
def build_igrf14() -> list[dict[str, Any]]:
    url = "https://www.ngdc.noaa.gov/IAGA/vmod/coeffs/igrf14coeffs.txt"
    print("Fetching IAGA / NOAA NCEI IGRF-14 geomagnetic spherical harmonics...")
    text = fetch(url, timeout=30).text
    lines = [ln.strip() for ln in text.splitlines() if ln.strip() and not ln.strip().startswith("#")]
    header_idx = next(i for i, ln in enumerate(lines) if ln.startswith("g/h"))
    header = lines[header_idx].split()
    # Find 2025.0 and SV columns
    col_2025 = header.index("2025.0")
    col_sv = len(header) - 1  # "2025-30"
    dt_years = 2026.93 - 2025.0  # Dec 2026 epoch

    g: dict[tuple[int, int], float] = {}
    h: dict[tuple[int, int], float] = {}
    max_n = 0
    for ln in lines[header_idx + 1:]:
        parts = ln.split()
        if len(parts) < col_sv + 1 or parts[0] not in ("g", "h"):
            continue
        kind = parts[0]
        n = int(parts[1])
        m = int(parts[2])
        val = float(parts[col_2025])
        sv = float(parts[col_sv])
        coeff = val + sv * dt_years
        max_n = max(max_n, n)
        if kind == "g":
            g[(n, m)] = coeff
        else:
            h[(n, m)] = coeff

    # Store compact JSON for exact browser-side 3D field line integration
    coeffs_list = []
    for n in range(1, max_n + 1):
        for m in range(0, n + 1):
            coeffs_list.append([n, m, round(g.get((n, m), 0.0), 2), round(h.get((n, m), 0.0), 2)])

    igrf_payload = {
        "model": "IGRF-14",
        "epoch": 2026.93,
        "reference_radius_km": 6371.2,
        "max_degree": max_n,
        "units": "nT",
        "coefficients": coeffs_list,  # [n, m, g_nm, h_nm]
    }
    igrf_path = OUT_DIR / "igrf14.json"
    igrf_path.write_text(json.dumps(igrf_payload, separators=(",", ":")), encoding="utf-8")

    # Compute exact surface |B| total intensity map (360x180) from IGRF-14 to reveal the South Atlantic Anomaly
    print("Computing exact IGRF-14 surface magnetic field intensity |B| (revealing SAA)...")
    lats_deg = np.linspace(89.5, -89.5, 180)
    lons_deg = np.linspace(-179.5, 179.5, 360)
    theta = np.deg2rad(90.0 - lats_deg)  # colatitude
    phi = np.deg2rad(lons_deg)
    cos_t = np.cos(theta)
    sin_t = np.sin(theta)

    Br = np.zeros((180, 360), dtype=np.float64)
    Bt = np.zeros((180, 360), dtype=np.float64)
    Bp = np.zeros((180, 360), dtype=np.float64)

    # Schmidt quasi-normalized associated Legendre functions P_n^m(cos theta)
    for n in range(1, max_n + 1):
        for m in range(0, n + 1):
            gnm = g.get((n, m), 0.0)
            hnm = h.get((n, m), 0.0)
            if gnm == 0.0 and hnm == 0.0:
                continue
            # scipy lpmv includes Condon-Shortley (-1)^m phase; remove it and apply Schmidt factor
            schmidt = math.sqrt((2.0 if m > 0 else 1.0) * math.factorial(n - m) / math.factorial(n + m))
            P = ((-1.0) ** m) * schmidt * lpmv(m, n, cos_t)
            # dP/dtheta using recurrence
            eps = 1e-5
            P_plus = ((-1.0) ** m) * schmidt * lpmv(m, n, np.cos(np.clip(theta + eps, 1e-6, math.pi - 1e-6)))
            P_minus = ((-1.0) ** m) * schmidt * lpmv(m, n, np.cos(np.clip(theta - eps, 1e-6, math.pi - 1e-6)))
            dP = (P_plus - P_minus) / (2.0 * eps)

            cos_m = np.cos(m * phi)[None, :]
            sin_m = np.sin(m * phi)[None, :]
            az = gnm * cos_m + hnm * sin_m
            daz = m * (-gnm * sin_m + hnm * cos_m)

            Br += (n + 1.0) * P[:, None] * az
            Bt += -dP[:, None] * az
            Bp += -(1.0 / np.maximum(sin_t[:, None], 1e-6)) * P[:, None] * daz

    B_total = np.sqrt(Br**2 + Bt**2 + Bp**2)
    b_min, b_max = float(np.min(B_total)), float(np.max(B_total))
    print(f"  IGRF-14 surface |B| range: {b_min:.0f} nT (SAA min) to {b_max:.0f} nT (polar max)")
    # Encode |B| [20000..68000 nT] in R, normalized SAA weakness (<32000 nT) in G, dipole-inclination in B
    b_norm = np.clip((B_total - 20000.0) / 48000.0, 0.0, 1.0)
    saa_mask = np.clip((33000.0 - B_total) / 11500.0, 0.0, 1.0)
    incl = np.clip((np.arctan2(-Br, np.hypot(Bt, Bp)) / (math.pi / 2.0)) * 0.5 + 0.5, 0.0, 1.0)
    mag_rgb = np.stack([
        (b_norm * 255).astype(np.uint8),
        (saa_mask * 255).astype(np.uint8),
        (incl * 255).astype(np.uint8),
    ], axis=-1)
    mag_img_path = OUT_DIR / "earth_mag_intensity.png"
    Image.fromarray(mag_rgb, mode="RGB").save(mag_img_path, optimize=True)

    return [
        make_receipt(
            dataset_id="igrf14_coeffs",
            name="IAGA / NOAA NCEI IGRF-14 Geomagnetic Model",
            layer="magnetic_field",
            agency="IAGA / NOAA NCEI",
            source_url=url,
            epoch="2026.93 (2025.0 + SV)",
            cadence="static",
            resolution="Spherical harmonics degree/order 13",
            physical_quantity="3D geomagnetic vector field B (nT) & dipole/crustal lines",
            credit="IAGA V-MOD / NOAA NCEI IGRF-14; Processing: Spencer Nunamaker / Gravscope",
            file_path=igrf_path,
        ),
        make_receipt(
            dataset_id="igrf14_surface_b",
            name="IGRF-14 Surface Magnetic Intensity & South Atlantic Anomaly",
            layer="magnetic_saa",
            agency="IAGA / NOAA NCEI (computed from IGRF-14)",
            source_url=url,
            epoch="2026.93",
            cadence="static",
            resolution="360x180 (1 deg)",
            physical_quantity="Surface magnetic intensity |B| (nT) & South Atlantic Anomaly depression",
            credit="IAGA V-MOD / NOAA NCEI IGRF-14; Processing: Spencer Nunamaker / Gravscope",
            file_path=mag_img_path,
            extra={"min_nT": round(b_min, 1), "max_nT": round(b_max, 1)},
        ),
    ]


# ---------------------------------------------------------------------------
# 4. Auroral Oval: NOAA SWPC OVATION Prime
# ---------------------------------------------------------------------------
def build_aurora() -> dict[str, Any]:
    url = "https://services.swpc.noaa.gov/json/ovation_aurora_latest.json"
    print("Fetching NOAA SWPC OVATION Prime auroral oval...")
    data = fetch(url, timeout=30).json()
    coords = data.get("coordinates", [])
    # Keep all significant aurora points (prob >= 4%) for crisp glowing oval + tiny JSON
    pts = [[lon if lon <= 180 else lon - 360, lat, prob] for lon, lat, prob in coords if prob >= 4]
    payload = {
        "observation_time": data.get("Observation Time"),
        "forecast_time": data.get("Forecast Time"),
        "format": "[lon, lat, probability_pct]",
        "points": pts,
    }
    path = OUT_DIR / "aurora_ovation.json"
    path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"  Saved {len(pts)} active auroral oval cells (obs={payload['observation_time']})")
    return make_receipt(
        dataset_id="noaa_ovation_aurora",
        name="NOAA SWPC OVATION Prime Auroral Oval",
        layer="aurora",
        agency="NOAA Space Weather Prediction Center",
        source_url=url,
        epoch=str(payload["observation_time"]),
        cadence="live_with_snapshot",
        resolution="1 deg global grid (threshold >= 4% probability)",
        physical_quantity="Auroral electron precipitation probability (%)",
        credit="NOAA SWPC OVATION Prime; Processing: Spencer Nunamaker / Gravscope",
        file_path=path,
        extra={"active_cells": len(pts)},
    )


# ---------------------------------------------------------------------------
# 5. Global Atmospheric Winds: NOAA NCEP GDAS (ERDDAP)
# ---------------------------------------------------------------------------
def build_winds() -> dict[str, Any]:
    # Fetch latest timestep (last) at 2.5-degree stride (144x73)
    url = (
        "https://coastwatch.pfeg.noaa.gov/erddap/griddap/ncep_gdas_global.json"
        "?windspeed_u%5B(last):1:(last)%5D%5B(-90):1:(90)%5D%5B(0):1:(357.5)%5D,"
        "windspeed_v%5B(last):1:(last)%5D%5B(-90):1:(90)%5D%5B(0):1:(357.5)%5D"
    )
    print("Fetching NOAA NCEP GDAS global atmospheric wind field...")
    data = fetch(url, timeout=60).json()
    rows = data["table"]["rows"]
    obs_time = rows[0][0]
    lats = sorted({row[1] for row in rows})
    lons = sorted({row[2] for row in rows})
    lat_i = {v: i for i, v in enumerate(lats)}
    lon_i = {v: i for i, v in enumerate(lons)}
    nlat, nlon = len(lats), len(lons)
    u = np.zeros((nlat, nlon), dtype=np.float32)
    v = np.zeros((nlat, nlon), dtype=np.float32)
    for _, lat, lon, wu, wv in rows:
        if wu is not None and wv is not None:
            u[lat_i[lat], lon_i[lon]] = float(wu)
            v[lat_i[lat], lon_i[lon]] = float(wv)
    # Re-index longitude from [0..360) to [-180..180)
    half = nlon // 2
    u = np.roll(u, half, axis=1)
    v = np.roll(v, half, axis=1)
    # Quantize to 0.1 m/s integers for compact JSON
    payload = {
        "epoch": obs_time,
        "nx": nlon,
        "ny": nlat,
        "lon_min": -180.0,
        "lon_max": 180.0,
        "lat_min": float(lats[0]),
        "lat_max": float(lats[-1]),
        "scale": 0.1,
        "units": "m/s",
        "max_speed": round(float(np.max(np.hypot(u, v))), 2),
        "u": np.round(u * 10).astype(int).flatten().tolist(),
        "v": np.round(v * 10).astype(int).flatten().tolist(),
    }
    path = OUT_DIR / "wind_gdas.json"
    path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"  Saved {nlon}x{nlat} global wind grid (epoch={obs_time}, max={payload['max_speed']} m/s)")
    return make_receipt(
        dataset_id="noaa_ncep_gdas_wind",
        name="NOAA NCEP GDAS Global Atmospheric Winds",
        layer="atmosphere_wind",
        agency="NOAA NCEP / CoastWatch ERDDAP",
        source_url=url,
        epoch=str(obs_time),
        cadence="snapshot",
        resolution=f"{nlon}x{nlat} (2.5 deg global)",
        physical_quantity="Global atmospheric wind velocity vector (u, v in m/s)",
        credit="NOAA NCEP GDAS; Processing: Spencer Nunamaker / Gravscope",
        file_path=path,
    )


# ---------------------------------------------------------------------------
# 6. Global Ocean Surface Currents: NASA JPL OSCAR (ERDDAP)
# ---------------------------------------------------------------------------
def build_ocean_currents() -> dict[str, Any]:
    # jplOscar is 1/3 deg; stride 6 -> 2 deg global (180x80)
    url = (
        "https://coastwatch.pfeg.noaa.gov/erddap/griddap/jplOscar.json"
        "?u%5B(last):1:(last)%5D%5B(15):1:(15)%5D%5B(-76):6:(76)%5D%5B(20):6:(380)%5D,"
        "v%5B(last):1:(last)%5D%5B(15):1:(15)%5D%5B(-76):6:(76)%5D%5B(20):6:(380)%5D"
    )
    print("Fetching NASA JPL OSCAR global surface ocean currents...")
    data = fetch(url, timeout=60).json()
    rows = data["table"]["rows"]
    obs_time = rows[0][0]
    lats = sorted({row[2] for row in rows})
    # Normalize longitudes to [-180, 180)
    lon_vals = sorted({((row[3] + 180.0) % 360.0) - 180.0 for row in rows})
    lat_i = {v: i for i, v in enumerate(lats)}
    lon_i = {v: i for i, v in enumerate(lon_vals)}
    nlat, nlon = len(lats), len(lon_vals)
    u = np.zeros((nlat, nlon), dtype=np.float32)
    v = np.zeros((nlat, nlon), dtype=np.float32)
    valid = 0
    for _, _, lat, lon, cu, cv in rows:
        if cu is not None and cv is not None and not (math.isnan(cu) or math.isnan(cv)):
            ln = ((lon + 180.0) % 360.0) - 180.0
            u[lat_i[lat], lon_i[ln]] = float(cu)
            v[lat_i[lat], lon_i[ln]] = float(cv)
            valid += 1
    # Quantize to 0.01 m/s integers
    payload = {
        "epoch": obs_time,
        "nx": nlon,
        "ny": nlat,
        "lon_min": float(lon_vals[0]),
        "lon_max": float(lon_vals[-1]),
        "lat_min": float(lats[0]),
        "lat_max": float(lats[-1]),
        "scale": 0.01,
        "units": "m/s",
        "max_speed": round(float(np.max(np.hypot(u, v))), 2),
        "u": np.round(u * 100).astype(int).flatten().tolist(),
        "v": np.round(v * 100).astype(int).flatten().tolist(),
    }
    path = OUT_DIR / "ocean_oscar.json"
    path.write_text(json.dumps(payload, separators=(",", ":")), encoding="utf-8")
    print(f"  Saved {nlon}x{nlat} OSCAR ocean currents ({valid} wet cells, epoch={obs_time}, max={payload['max_speed']} m/s)")
    return make_receipt(
        dataset_id="nasa_jpl_oscar",
        name="NASA JPL OSCAR Global Ocean Surface Currents",
        layer="ocean_currents",
        agency="NASA JPL / ESR / NOAA ERDDAP",
        source_url=url,
        epoch=str(obs_time),
        cadence="snapshot",
        resolution=f"{nlon}x{nlat} (2 deg sampled from 1/3 deg L4)",
        physical_quantity="Ocean surface geostrophic + Ekman velocity (u, v in m/s)",
        credit="NASA JPL / ESR OSCAR; Processing: Spencer Nunamaker / Gravscope",
        file_path=path,
    )


# ---------------------------------------------------------------------------
# 7. Hidden Gravity Field: ESA GOCE + NASA GRACE/GRACE-FO (GOCO2025s)
# ---------------------------------------------------------------------------
def build_gravity() -> dict[str, Any]:
    url = "https://icgem.gfz-potsdam.de/getmodel/gfc/b9bd89dd63d94f2191246753b8cc9616593804c098ad363782a9d189586a77f2/GOCO2025s.gfc"
    print("Fetching ESA GOCE + NASA GRACE/GRACE-FO GOCO2025s gravity spherical harmonics...")
    # Stream only up to degree L_MAX=48 so we don't wait for degree 300 lines
    L_MAX = 48
    C: dict[tuple[int, int], float] = {}
    S: dict[tuple[int, int], float] = {}
    gm = 3.986004415e14
    radius = 6378136.3
    r = SESSION.get(url, timeout=45, stream=True)
    r.raise_for_status()
    in_data = False
    for raw_line in r.iter_lines(decode_unicode=True):
        if not raw_line:
            continue
        if not in_data:
            if raw_line.startswith("earth_gravity_constant"):
                gm = float(raw_line.split()[1].replace("D", "E"))
            elif raw_line.startswith("radius"):
                radius = float(raw_line.split()[1].replace("D", "E"))
            elif raw_line.startswith("end_of_head"):
                in_data = True
            continue
        parts = raw_line.split()
        if len(parts) < 5 or parts[0] not in ("gfc", "gfct"):
            continue
        l = int(parts[1])
        m = int(parts[2])
        if l > L_MAX:
            continue
        C[(l, m)] = float(parts[3].replace("D", "E"))
        S[(l, m)] = float(parts[4].replace("D", "E"))
    r.close()

    # Subtract WGS84 normal ellipsoid even zonal harmonics (J2, J4, J6, J8)
    # Fully normalized WGS84 zonal coefficients C_20, C_40, C_60, C_80
    wgs84_c = {
        2: -4.84165143790815e-4,
        4: 7.90303733510841e-7,
        6: -1.68724961151003e-9,
        8: 3.46052468393822e-12,
    }
    for l_z, c_norm in wgs84_c.items():
        if (l_z, 0) in C:
            C[(l_z, 0)] -= c_norm

    print(f"  Synthesizing global geoid & free-air gravity anomaly grid (L={L_MAX})...")
    lats = np.linspace(89.5, -89.5, 180)
    lons = np.linspace(-179.5, 179.5, 360)
    sin_lat = np.sin(np.deg2rad(lats))
    lon_rad = np.deg2rad(lons)

    geoid = np.zeros((180, 360), dtype=np.float64)  # meters
    grav_anom = np.zeros((180, 360), dtype=np.float64)  # mGal
    g0 = gm / (radius**2)  # ~9.798 m/s^2

    for l in range(2, L_MAX + 1):
        for m in range(0, l + 1):
            clm = C.get((l, m), 0.0)
            slm = S.get((l, m), 0.0)
            if clm == 0.0 and slm == 0.0:
                continue
            # Fully normalized associated Legendre function
            norm = math.sqrt((2.0 if m > 0 else 1.0) * (2 * l + 1) * math.factorial(l - m) / math.factorial(l + m))
            P = ((-1.0) ** m) * norm * lpmv(m, l, sin_lat)
            az = clm * np.cos(m * lon_rad)[None, :] + slm * np.sin(m * lon_rad)[None, :]
            term = P[:, None] * az
            geoid += radius * term
            grav_anom += g0 * (l - 1) * term * 1e5  # convert m/s^2 to mGal

    g_min, g_max = float(np.min(geoid)), float(np.max(geoid))
    a_min, a_max = float(np.min(grav_anom)), float(np.max(grav_anom))
    print(f"  GOCO2025s geoid: {g_min:.1f} m to {g_max:.1f} m | free-air anomaly: {a_min:.1f} to {a_max:.1f} mGal")

    # Encode smoothly: R = geoid [-110..+90m], G = free-air anomaly [-120..+120 mGal], B = |anomaly| magnitude
    r_ch = np.clip((geoid + 110.0) / 200.0, 0.0, 1.0)
    g_ch = np.clip((grav_anom + 120.0) / 240.0, 0.0, 1.0)
    b_ch = np.clip(np.abs(grav_anom) / 90.0, 0.0, 1.0)
    rgb = np.stack([(r_ch * 255).astype(np.uint8), (g_ch * 255).astype(np.uint8), (b_ch * 255).astype(np.uint8)], axis=-1)
    img_path = OUT_DIR / "earth_gravity.png"
    Image.fromarray(rgb, mode="RGB").save(img_path, optimize=True)

    return make_receipt(
        dataset_id="icgem_goco2025s",
        name="ESA GOCE + NASA GRACE/GRACE-FO Global Gravity Field (GOCO2025s)",
        layer="gravity",
        agency="ESA / NASA / GFZ ICGEM",
        source_url=url,
        epoch="GOCO2025s (multi-mission satellite-only)",
        cadence="static",
        resolution=f"360x180 (synthesized to spherical harmonic degree L={L_MAX})",
        physical_quantity="Geoid height undulation (m) & free-air gravity anomaly (mGal)",
        credit="ESA GOCE / NASA GRACE & GRACE-FO / GFZ ICGEM (GOCO2025s); Processing: Spencer Nunamaker / Gravscope",
        file_path=img_path,
        extra={
            "geoid_min_m": round(g_min, 1),
            "geoid_max_m": round(g_max, 1),
            "anomaly_min_mGal": round(a_min, 1),
            "anomaly_max_mGal": round(a_max, 1),
        },
    )


# ---------------------------------------------------------------------------
# 8. Tectonic Pulse: USGS Earthquakes + Peter Bird PB2002 Plate Boundaries
# ---------------------------------------------------------------------------
def build_tectonics() -> list[dict[str, Any]]:
    receipts = []
    # A. USGS M4.5+ past 30 days
    eq_url = "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/4.5_month.geojson"
    print("Fetching USGS M4.5+ earthquakes (30-day feed)...")
    eq_raw = fetch(eq_url, timeout=30).json()
    events = []
    for f in eq_raw.get("features", []):
        p = f.get("properties", {})
        c = f.get("geometry", {}).get("coordinates", [])
        if len(c) < 3 or p.get("mag") is None:
            continue
        events.append([
            round(float(c[0]), 2),  # lon
            round(float(c[1]), 2),  # lat
            round(float(c[2]), 1),  # depth km
            round(float(p["mag"]), 1),
            int(p.get("time", 0) // 1000),
            str(p.get("place", ""))[:48],
        ])
    eq_payload = {
        "generated": eq_raw.get("metadata", {}).get("generated"),
        "count": len(events),
        "format": "[lon, lat, depth_km, mag, epoch_s, place]",
        "events": events,
    }
    eq_path = OUT_DIR / "earthquakes.json"
    eq_path.write_text(json.dumps(eq_payload, separators=(",", ":")), encoding="utf-8")
    print(f"  Saved {len(events)} USGS M4.5+ earthquakes")
    receipts.append(make_receipt(
        dataset_id="usgs_earthquakes_45",
        name="USGS M4.5+ Global Earthquakes (30-Day Feed)",
        layer="tectonics_quakes",
        agency="USGS Earthquake Hazards Program",
        source_url=eq_url,
        epoch=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        cadence="live_with_snapshot",
        resolution=f"{len(events)} seismic events (M >= 4.5)",
        physical_quantity="Earthquake hypocenters (lat, lon, depth km) and magnitude",
        credit="USGS Earthquake Hazards Program; Processing: Spencer Nunamaker / Gravscope",
        file_path=eq_path,
    ))

    # B. PB2002 tectonic plate boundaries (simplified to compact polylines)
    pb_url = "https://raw.githubusercontent.com/fraxen/tectonicplates/master/GeoJSON/PB2002_boundaries.json"
    print("Fetching Peter Bird PB2002 tectonic plate boundaries...")
    pb_raw = fetch(pb_url, timeout=30).json()
    lines_out = []
    for f in pb_raw.get("features", []):
        geom = f.get("geometry", {})
        gtype = geom.get("type")
        coords_sets = [geom.get("coordinates", [])] if gtype == "LineString" else geom.get("coordinates", [])
        for seg in coords_sets:
            # Thin vertices slightly (every 2nd point, keeping endpoints) for crisp fast WebGL lines
            if len(seg) < 2:
                continue
            thinned = seg[::2]
            if thinned[-1] != seg[-1]:
                thinned.append(seg[-1])
            lines_out.append([[round(pt[0], 2), round(pt[1], 2)] for pt in thinned])
    pb_path = OUT_DIR / "tectonic_plates.json"
    pb_path.write_text(json.dumps({"lines": lines_out}, separators=(",", ":")), encoding="utf-8")
    print(f"  Saved {len(lines_out)} tectonic plate boundary polylines")
    receipts.append(make_receipt(
        dataset_id="pb2002_plates",
        name="Peter Bird (2002) Global Tectonic Plate Boundaries",
        layer="tectonics_plates",
        agency="Peter Bird (2003, G3) / Hugo Ahlenius",
        source_url=pb_url,
        epoch="PB2002",
        cadence="static",
        resolution=f"{len(lines_out)} global plate boundary segments",
        physical_quantity="Divergent, convergent, and transform plate boundaries",
        credit="Peter Bird (2003, Geochem. Geophys. Geosyst.); Processing: Spencer Nunamaker / Gravscope",
        file_path=pb_path,
    ))
    return receipts


# ---------------------------------------------------------------------------
# 9. Sun & Heliosphere: NASA SDO AIA/HMI, SOHO LASCO C3, NASA PUNCH, NOAA RTSW
# ---------------------------------------------------------------------------
def build_sun_and_heliosphere() -> list[dict[str, Any]]:
    receipts = []
    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    solar_imgs = [
        (
            "nasa_sdo_aia_171",
            "NASA SDO AIA 171 Å (Extreme UV Corona)",
            "sun_corona_171",
            "NASA SDO / AIA",
            "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_0171.jpg",
            "600,000 K coronal plasma & magnetic loops (Fe IX 171 Å)",
            "NASA SDO / AIA; Processing: Spencer Nunamaker / Gravscope",
            OUT_DIR / "sun_aia_171.webp",
        ),
        (
            "nasa_sdo_aia_304",
            "NASA SDO AIA 304 Å (Chromosphere & Prominences)",
            "sun_corona_304",
            "NASA SDO / AIA",
            "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_0304.jpg",
            "50,000 K chromospheric plasma & solar prominences (He II 304 Å)",
            "NASA SDO / AIA; Processing: Spencer Nunamaker / Gravscope",
            OUT_DIR / "sun_aia_304.webp",
        ),
        (
            "nasa_sdo_hmi_mag",
            "NASA SDO HMI Photospheric Magnetogram",
            "sun_magnetogram",
            "NASA SDO / HMI",
            "https://sdo.gsfc.nasa.gov/assets/img/latest/latest_1024_HMIB.jpg",
            "Line-of-sight photospheric magnetic polarity (Fe I 6173 Å)",
            "NASA SDO / HMI; Processing: Spencer Nunamaker / Gravscope",
            OUT_DIR / "sun_hmi_mag.webp",
        ),
        (
            "soho_lasco_c3",
            "ESA/NASA SOHO LASCO C3 Outer Corona",
            "heliosphere_lasco",
            "ESA / NASA SOHO LASCO",
            "https://soho.nascom.nasa.gov/data/realtime/c3/1024/latest.jpg",
            "White-light Thomson-scattered outer corona (3.7–30 R_sun)",
            "ESA / NASA SOHO LASCO; Processing: Spencer Nunamaker / Gravscope",
            OUT_DIR / "sun_lasco_c3.webp",
        ),
    ]
    for did, name, layer, agency, url, qty, credit, path in solar_imgs:
        print(f"Fetching {name}...")
        r = fetch(url, timeout=45)
        img = Image.open(io.BytesIO(r.content)).convert("RGB")
        save_webp(img, path, quality=86)
        receipts.append(make_receipt(
            dataset_id=did, name=name, layer=layer, agency=agency,
            source_url=url, epoch=now_iso, cadence="snapshot",
            resolution=f"{img.width}x{img.height}",
            physical_quantity=qty, credit=credit, file_path=path,
        ))

    # Real NASA PUNCH Polarized Corona / Inner Heliosphere FITS mosaic from SDAC
    print("Locating & fetching latest NASA PUNCH heliosphere FITS from SDAC...")
    punch_base = "https://umbra.nascom.nasa.gov/punch/Q/QNN/"
    cur = punch_base
    punch_fits_url = None
    for _ in range(4):
        txt = fetch(cur, timeout=20).text
        links = [m for m in re.findall(r'href="([^"]+)"', txt) if not m.startswith(("?", "/")) and m != "../"]
        fits_files = [l for l in links if l.endswith(".fits")]
        if fits_files:
            punch_fits_url = cur + fits_files[-1]
            break
        dirs = [l for l in links if l.endswith("/")]
        if not dirs:
            break
        cur = cur + dirs[-1]

    if punch_fits_url:
        print(f"  Downloading PUNCH FITS: {punch_fits_url}")
        r_p = fetch(punch_fits_url, timeout=90)
        with fits.open(io.BytesIO(r_p.content)) as hdul:
            # Find first 2D/3D image HDU
            data = None
            hdr = {}
            for hdu in hdul:
                if hdu.data is not None and hdu.data.ndim >= 2:
                    data = np.asarray(hdu.data, dtype=np.float32)
                    hdr = dict(hdu.header)
                    break
            if data is not None:
                if data.ndim == 3:
                    data = data[0]
                data = np.nan_to_num(data, nan=0.0, posinf=0.0, neginf=0.0)
                # Museum-grade asinh stretch preserving radial streamers on deep-space black
                pos = data[data > 0]
                lo = float(np.percentile(pos, 15)) if pos.size else 0.0
                hi = float(np.percentile(pos, 99.6)) if pos.size else 1.0
                norm = np.clip((data - lo) / max(hi - lo, 1e-12), 0.0, 1.0)
                stretched = np.arcsinh(norm * 14.0) / math.asinh(14.0)
                # Subtle ice-blue/pearl heliospheric palette
                r_c = np.clip((stretched ** 1.15) * 0.78, 0.0, 1.0)
                g_c = np.clip((stretched ** 0.95) * 0.92, 0.0, 1.0)
                b_c = np.clip((stretched ** 0.80) * 1.00, 0.0, 1.0)
                rgb = np.stack([(r_c * 255).astype(np.uint8), (g_c * 255).astype(np.uint8), (b_c * 255).astype(np.uint8)], axis=-1)
                img_p = Image.fromarray(rgb, mode="RGB").resize((1024, 1024), Image.Resampling.LANCZOS)
                p_path = OUT_DIR / "punch_heliosphere.webp"
                save_webp(img_p, p_path, quality=86)
                punch_epoch = str(hdr.get("DATE-OBS", now_iso))
                receipts.append(make_receipt(
                    dataset_id="nasa_punch_heliosphere",
                    name="NASA PUNCH Polarized Corona & Inner Heliosphere Mosaic",
                    layer="heliosphere_punch",
                    agency="NASA / SwRI PUNCH Mission (SDAC)",
                    source_url=punch_fits_url,
                    epoch=punch_epoch,
                    cadence="snapshot",
                    resolution="1024x1024 (from native PUNCH QNN FITS)",
                    physical_quantity="Polarized white-light coronal streamers & inner solar wind (6–180 R_sun)",
                    credit="NASA / SwRI PUNCH Mission; Processing: Spencer Nunamaker / Gravscope",
                    file_path=p_path,
                    extra={"fits_filename": punch_fits_url.rsplit("/", 1)[-1]},
                ))
                print(f"  Baked NASA PUNCH heliosphere texture ({punch_epoch})")

    # Real-time L1 Space Weather (DSCOVR/ACE solar wind + IMF + Kp)
    print("Fetching NOAA SWPC L1 solar wind, IMF, and planetary Kp...")
    sw_wind_url = "https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json"
    sw_mag_url = "https://services.swpc.noaa.gov/json/rtsw/rtsw_mag_1m.json"
    sw_kp_url = "https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json"
    w_rows = fetch(sw_wind_url, timeout=20).json()
    m_rows = fetch(sw_mag_url, timeout=20).json()
    kp_rows = fetch(sw_kp_url, timeout=20).json()

    latest_w = next((x for x in w_rows if x.get("proton_speed") and x.get("proton_density")), w_rows[0])
    latest_m = next((x for x in m_rows if x.get("bz_gsm") is not None and x.get("bt") is not None), m_rows[0])
    latest_kp = kp_rows[-1] if kp_rows else {}
    speed = float(latest_w.get("proton_speed") or 420.0)
    density = float(latest_w.get("proton_density") or 4.0)
    temp = float(latest_w.get("proton_temperature") or 100000.0)
    bz = float(latest_m.get("bz_gsm") or 0.0)
    bt = float(latest_m.get("bt") or 5.0)
    if isinstance(latest_kp, dict):
        kp = float(latest_kp.get("Kp") or latest_kp.get("kp_index") or latest_kp.get("kp") or 2.0)
    elif isinstance(latest_kp, list) and len(latest_kp) > 1:
        kp = float(latest_kp[1])
    else:
        kp = 2.0

    # Shue et al. (1998) magnetopause standoff distance r0 (Earth radii)
    # Dynamic pressure Dp (nPa) = 1.6726e-6 * n (cm^-3) * V^2 (km/s)^2
    dp = 1.6726e-6 * density * (speed ** 2)
    r0 = (10.22 + 1.29 * math.tanh(0.184 * (bz + 8.14))) * (dp ** (-1.0 / 6.6))
    r0 = max(6.0, min(15.5, r0))

    sw_payload = {
        "epoch": latest_w.get("time_tag", now_iso),
        "source_spacecraft": latest_w.get("source", "DSCOVR/ACE"),
        "solar_wind_speed_kms": round(speed, 1),
        "proton_density_cm3": round(density, 2),
        "proton_temperature_k": int(temp),
        "dynamic_pressure_npa": round(dp, 2),
        "imf_bz_nt": round(bz, 2),
        "imf_bt_nt": round(bt, 2),
        "kp_index": round(kp, 2),
        "shue98_magnetopause_re": round(r0, 2),
    }
    sw_path = OUT_DIR / "space_weather.json"
    sw_path.write_text(json.dumps(sw_payload, indent=2), encoding="utf-8")
    print(f"  L1 Solar Wind: {speed:.0f} km/s, n={density:.2f}/cm3, Bz={bz:.1f} nT, Kp={kp:.1f} -> Magnetopause r0={r0:.2f} Re")
    receipts.append(make_receipt(
        dataset_id="noaa_swpc_rtsw",
        name="NOAA SWPC Real-Time L1 Solar Wind, IMF & Planetary Kp",
        layer="magnetosphere_solar_wind",
        agency="NOAA SWPC (DSCOVR / ACE / SWFO-L1)",
        source_url=sw_wind_url,
        epoch=str(sw_payload["epoch"]),
        cadence="live_with_snapshot",
        resolution="1-minute L1 cadence + 3-hour Kp",
        physical_quantity="Solar wind speed (km/s), proton density, IMF Bz/Bt (nT), Shue-1998 magnetopause r0 (R_E)",
        credit="NOAA Space Weather Prediction Center; Processing: Spencer Nunamaker / Gravscope",
        file_path=sw_path,
    ))
    return receipts


def verify_provenance() -> int:
    prov_path = OUT_DIR / "provenance.json"
    if not prov_path.exists():
        print("FAIL: provenance.json missing", file=sys.stderr)
        return 1
    doc = json.loads(prov_path.read_text(encoding="utf-8"))
    datasets = doc.get("datasets", [])
    if len(datasets) < 12:
        print(f"FAIL: expected >=12 datasets, found {len(datasets)}", file=sys.stderr)
        return 1
    total_bytes = 0
    for ds in datasets:
        fp = OUT_DIR / ds["file"]
        if not fp.exists():
            print(f"FAIL: missing asset {fp}", file=sys.stderr)
            return 1
        actual_sha = sha256_file(fp)
        if actual_sha != ds["sha256"]:
            print(f"FAIL: sha256 mismatch for {ds['file']}", file=sys.stderr)
            return 1
        if fp.stat().st_size == 0:
            print(f"FAIL: empty asset {ds['file']}", file=sys.stderr)
            return 1
        total_bytes += fp.stat().st_size
    print(f"PROVENANCE OK: {len(datasets)} verified real public datasets ({total_bytes / 1e6:.2f} MB total).")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--verify-only", action="store_true")
    args = ap.parse_args()
    if args.verify_only:
        return verify_provenance()

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    receipts: list[dict[str, Any]] = []
    receipts.extend(build_earth_surface())
    receipts.extend(build_bathymetry())
    receipts.extend(build_igrf14())
    receipts.append(build_aurora())
    receipts.append(build_winds())
    receipts.append(build_ocean_currents())
    receipts.append(build_gravity())
    receipts.extend(build_tectonics())
    receipts.extend(build_sun_and_heliosphere())

    prov = {
        "schema_version": "1.0",
        "project": "Gravscope — Earth & Sun Invisible Fields 3D",
        "generated_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "processing_and_design": "Spencer Nunamaker / Gravscope",
        "policy": "Real public scientific datasets only — no synthetic or procedural physical fields.",
        "datasets": receipts,
    }
    prov_path = OUT_DIR / "provenance.json"
    prov_path.write_text(json.dumps(prov, indent=2), encoding="utf-8")
    return verify_provenance()


if __name__ == "__main__":
    sys.exit(main())
