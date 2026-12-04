#!/usr/bin/env python3
"""Read small, pinned portions of a public ZIP/ZIP64 science archive.

A strict 206/Content-Range receipt is required for every remote read. 200
responses are closed without consuming the body. No extraction beyond the
explicit member list, no execution, and no automatic full-file fallback.
"""
import argparse
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path

MIB = 1 << 20


class RangedZip(io.RawIOBase):
    def __init__(self, url, budget=64*MIB, time_limit=35):
        super().__init__()
        self.url, self.budget, self.timeout = url, budget, time_limit
        self.size, self.pos, self.received, self.marker = None, 0, 0, None
        self.etag, self.modified = None, None
        self.requests = []
        self._get(0, 0)

    def _get(self, lo, hi):
        n = hi-lo+1
        if n <= 0 or self.received+n > self.budget:
            raise ValueError(f"Byte cap exceeded: next {n}, prior {self.received}, cap {self.budget}")
        headers = {"Range": f"bytes={lo}-{hi}", "Accept-Encoding": "identity"}
        if self.marker:
            headers["If-Range"] = self.marker
        with urllib.request.urlopen(urllib.request.Request(self.url, headers=headers), timeout=self.timeout) as r:
            actual = r.headers.get("Content-Range", "")
            if r.status != 206:
                raise IOError(f"Range {lo}-{hi} gave HTTP {r.status}; response body not read")
            match = re.fullmatch(r"bytes (\d+)-(\d+)/(\d+)", actual)
            if not match or tuple(map(int, match.groups()[:2])) != (lo, hi):
                raise IOError(f"Invalid Content-Range for {lo}-{hi}: {actual!r}")
            total = int(match[3])
            if not (0 <= lo <= hi < total) or (self.size is not None and self.size != total):
                raise IOError("Archive size inconsistent across ranged responses")
            if r.headers.get("Content-Encoding", "identity").lower() != "identity":
                raise IOError("Ranged endpoint returned an unexpected content encoding")
            etag, modified = r.headers.get("ETag"), r.headers.get("Last-Modified")
            if self.size is not None and (etag != self.etag or modified != self.modified):
                raise IOError("Archive validator changed across ranged responses")
            self.size, self.etag, self.modified = total, etag, modified
            self.marker = etag if etag and not etag.startswith("W/") else modified
            body = r.read(n+1)
            self.received += len(body)
            if len(body) != n:
                raise IOError("Range body has unexpected length")
            self.requests.append({"http": r.status, "content_range": actual, "bytes": len(body)})
            return body

    def readable(self):
        return True

    def seekable(self):
        return True

    def seek(self, off, whence=0):
        new = off + (0 if whence == 0 else self.pos if whence == 1 else self.size if whence == 2 else -1)
        if new < 0 or whence not in (0, 1, 2):
            raise ValueError("Invalid seek")
        self.pos = new
        return self.pos

    def tell(self):
        return self.pos

    def read(self, n=-1):
        if self.pos >= self.size or n == 0:
            return b""
        if n is None or n < 0:
            n = self.size - self.pos
        hi = min(self.size-1, self.pos+n-1)
        if self.received + hi - self.pos + 1 > self.budget:
            raise IOError("Read would exceed the strict archive byte cap")
        out = bytearray()
        while self.pos <= hi:
            stop = min(hi, self.pos + 4*MIB - 1)
            chunk = self._get(self.pos, stop)
            out.extend(chunk)
            self.pos += len(chunk)
        return bytes(out)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("url")
    p.add_argument("output", type=Path)
    p.add_argument("--probe-only", action="store_true")
    p.add_argument("--select", metavar="JSON_ARRAY_FILE", type=Path)
    p.add_argument("--cap-mib", type=int, default=64)
    a = p.parse_args()
    a.output.mkdir(parents=True, exist_ok=True)
    names = json.loads(a.select.read_text()) if a.select else []
    if not isinstance(names, list) or len(names) > 20 or not all(isinstance(x,str) for x in names) or len(set(names)) != len(names):
        raise ValueError("Provide at most 20 distinct exact member names")
    f = RangedZip(a.url, budget=a.cap_mib*MIB)
    receipt = {"archive_size_bytes": f.size, "etag": f.etag, "last_modified": f.modified,
               "received_bytes": f.received, "ranges": f.requests, "extracted": []}
    try:
        if not a.probe_only:
            with zipfile.ZipFile(f) as z:
                items = z.infolist()
                receipt["member_count"] = len(items)
                lookup = {}
                with (a.output/"members.jsonl").open("w") as inventory:
                    for m in items:
                        row = {"member":m.filename,"bytes":m.file_size,"compressed_bytes":m.compress_size,
                               "header_offset":m.header_offset,"crc32":f"{m.CRC:08x}"}
                        inventory.write(json.dumps(row)+"\n")
                        if m.filename in names:
                            if m.filename in lookup:
                                raise ValueError(f"Duplicate ZIP member {m.filename!r}")
                            lookup[m.filename] = m
                for i, name in enumerate(names):
                    m = lookup[name]
                    if m.is_dir() or m.file_size > 16*MIB or m.compress_size > 16*MIB:
                        raise ValueError(f"Member outside predeclared limits: {name!r}")
                    with z.open(m) as ext:
                        data = ext.read(m.file_size+1)
                    if len(data) != m.file_size:
                        raise IOError(f"Incomplete ZIP member: {name!r}")
                    output = a.output / f"member-{i:02d}.bin"
                    output.write_bytes(data)
                    receipt["extracted"].append({"member":name,"bytes":len(data),"crc32":f"{m.CRC:08x}",
                                                 "sha256":hashlib.sha256(data).hexdigest(),"path":output.name})
    finally:
        receipt["received_bytes"] = f.received
        (a.output/"receipt.json").write_text(json.dumps(receipt, indent=2)+"\n")
    print(json.dumps({k:v for k,v in receipt.items() if k != "ranges"}, indent=2))


if __name__ == "__main__":
    main()

