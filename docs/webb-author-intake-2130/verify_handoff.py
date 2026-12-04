#!/usr/bin/env python3
"""Verify a pinned handoff and inventory its data WITHOUT extracting it."""
import argparse
import collections
import csv
import hashlib
import io
import json
import math
import zipfile
from pathlib import Path

EXPECTED = "081f286b4925a837bf1cb0cfc397768d4d92b1b1e0a56f7896d626fec6cc75ac"
MAX_MEMBER = 512 * 1024 * 1024
MAX_TOTAL = 1024 * 1024 * 1024
MAX_COUNT = 128


def sha256(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for blob in iter(lambda:f.read(1<<20), b""):
            h.update(blob)
    return h.hexdigest()


def header_key(v):
    return "".join(x.lower() for x in v if x.isalnum())


def catalog_receipt(z, member):
    with z.open(member) as fd, io.TextIOWrapper(fd, encoding="utf-8-sig", newline="") as text:
        first = text.readline()
        delimiter = "\t" if first.count("\t") > first.count(",") else ","
        hdr = next(csv.reader([first], delimiter=delimiter))
        if not hdr:
            raise ValueError(f"Empty header in {member.filename!r}")
        norm = [header_key(k) for k in hdr]
        info = {"header":hdr,"rows":0,"wrong_width":0}
        dims = {i:collections.Counter() for i,k in enumerate(norm)
                if k in {"grade","field","fieldname","survey","catalog","catalogue","region", "label", "category", "votedclass", "partition", "role"}}
        co = {k:i for i,k in enumerate(norm) if k in {"ra","dec","raicrs","deicrs","ra2000","dec2000","radeg","decdeg"}}
        invalid = collections.Counter()
        for row in csv.reader(text, delimiter=delimiter):
            if not row or not any(x.strip() for x in row):
                continue
            info["rows"] += 1
            if len(row) != len(hdr):
                info["wrong_width"] += 1
                continue
            for i, c in dims.items():
                val = row[i].strip()
                if val in c or len(c)<200:
                    c[val] += 1
                else:
                    c["__EXCESS_DISTINCT__"] += 1
            for k, i in co.items():
                try:
                    x = float(row[i])
                    if not math.isfinite(x) or (k.startswith("ra") and not 0<=x<360) or (k.startswith("de") and not -90<=x<=90):
                        invalid[k] += 1
                except ValueError:
                    invalid[k] += 1
        if dims:
            info["categories"] = {hdr[i]:dict(c) for i,c in dims.items()}
        if co:
            info["invalid_coordinates"] = {k:invalid[k] for k in co}
        return info


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("zip", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    actual = sha256(args.zip)
    if actual != EXPECTED:
        raise ValueError(f"Unexpected handoff SHA-256 {actual}")
    receipt = {"zip_sha256":actual,"zip_bytes":args.zip.stat().st_size,"members":[]}
    with zipfile.ZipFile(args.zip) as z:
        members = z.infolist()
        names = [m.filename for m in members]
        if len(names) != len(set(names)) or len(names)>MAX_COUNT or sum(m.file_size for m in members)>MAX_TOTAL:
            raise ValueError("Duplicate names or uncompressed extent exceeds bounds")
        for m in members:
            if m.is_dir():
                continue
            if m.file_size > MAX_MEMBER:
                raise ValueError(f"Member exceeds the metadata intake cap: {m.filename!r}")
            h = hashlib.sha256()
            with z.open(m) as f:
                for chunk in iter(lambda:f.read(1<<20), b""):
                    h.update(chunk)
            row = dict(member=m.filename, bytes=m.file_size, compressed_bytes=m.compress_size,
                       crc32=f"{m.CRC:08x}", sha256=h.hexdigest())
            if Path(m.filename).suffix.lower() in {".csv",".tsv"}:
                row["table"] = catalog_receipt(z, m)
            receipt["members"].append(row)
    args.output.write_text(json.dumps(receipt, indent=2)+"\n")
    for m in receipt["members"]:
        print(m["member"], m["bytes"], m["sha256"], m.get("table"))


if __name__ == "__main__":
    main()

