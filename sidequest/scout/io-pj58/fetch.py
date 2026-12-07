"""Fetch the PJ58 Io inputs: JIRAM RDR images, JunoCam RDRs and NAIF SPICE kernels.

Writes sidequest/.work/io-pj58/{jiram,junocam,kernels}/ and inputs.json
(URL, bytes, SHA-256 for every file). Existing files are kept.
"""
import hashlib, json, pathlib, re, time, urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[2] / ".work" / "io-pj58"
JIRAM = "https://atmos.nmsu.edu/PDS/data/PDS4/juno_jiram_bundle/data_calibrated/orbit58/"
JNC = "https://planetarydata.jpl.nasa.gov/img/data/juno/JNOJNC_0028/DATA/RDR/JUPITER/ORBIT_58/"
NAIF = "https://naif.jpl.nasa.gov/pub/naif/"
KERNELS = [
    "generic_kernels/lsk/naif0012.tls", "generic_kernels/pck/pck00011.tpc",
    "generic_kernels/spk/planets/de440s.bsp", "JUNO/kernels/spk/jup388s.bsp",
    "JUNO/kernels/sclk/JNO_SCLKSCET.00213.tsc", "JUNO/kernels/fk/juno_v12.tf",
    "JUNO/kernels/ik/juno_jiram_v02.ti", "JUNO/kernels/ik/juno_junocam_v03.ti",
    "JUNO/kernels/spk/spk_rec_240118_240221_240226.bsp", "JUNO/kernels/spk/juno_struct_v04.bsp",
    "JUNO/kernels/ck/juno_sc_rec_240202_240204_v01.bc",
]
JUNOCAM = ["JNCR_2024034_58C00028_V01", "JNCR_2024034_58C00029_V01"]


def get(url, dest):
    if not dest.exists() or dest.stat().st_size < 1024 and dest.suffix not in (".LBL", ".TAB"):
        for attempt in range(4):
            data = urllib.request.urlopen(url, timeout=300).read()
            if not data.lstrip().startswith(b"<!DOCTYPE") and not data.lstrip().startswith(b"<html"):
                break
            time.sleep(2 + attempt * 3)  # the PDS imaging node intermittently answers HTTP 500 as HTML
        else:
            raise RuntimeError("server returned HTML for " + url)
        dest.write_bytes(data)
    data = dest.read_bytes()
    return dict(url=url, path=str(dest.relative_to(ROOT)), bytes=len(data), sha256=hashlib.sha256(data).hexdigest())


def main():
    records = []
    for sub in ("jiram", "junocam", "kernels"):
        (ROOT / sub).mkdir(parents=True, exist_ok=True)
    listing = urllib.request.urlopen(JIRAM, timeout=120).read().decode()
    names = sorted(set(re.findall(r'href="(JIR_(?:LOG_)?IMG_RDR_2024034T17\d{4}_V01\.(?:IMG|LBL|TAB))"', listing)))
    for name in names:
        records.append(get(JIRAM + name, ROOT / "jiram" / name))
    for pid in JUNOCAM:
        for ext in ("LBL", "IMG"):
            records.append(get(JNC + pid + "." + ext, ROOT / "junocam" / (pid + "." + ext)))
    for path in KERNELS:
        records.append(get(NAIF + path, ROOT / "kernels" / path.rsplit("/", 1)[1]))
    (ROOT / "inputs.json").write_text(json.dumps(records, indent=1))
    print(len(records), "files,", sum(r["bytes"] for r in records) / 1e6, "MB")


if __name__ == "__main__":
    main()
