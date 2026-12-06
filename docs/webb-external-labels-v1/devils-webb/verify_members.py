"""Verify exact release bytes of predeclared metadata matches; never assign a physical label."""
import csv, hashlib, io, json, sys, zipfile, zlib
from pathlib import Path
from PIL import Image
from verified_member_audit import manifest_for_release, SIZE, UNIT, SHA, MD5, png_problem
from verified_reader import VerifiedFile

manifest=Path(sys.argv[1])
source=Path(sys.argv[2])
out=Path(sys.argv[3])
out.mkdir()
targets=json.loads(source.read_text())
byname={r["name"]:r for r in targets}
assert len(byname)==len(targets)==11
assert sum(r["occulting_pair"] for r in targets)==3
assert len({r["devils_id"] for r in targets})==10
assert all(r["distance_arcsec"]<=2 for r in targets)
blocks,manifest_sha256=manifest_for_release(manifest)
path=Path.home()/".cache/gravscope-prep/dima-19147582-v1/training_images.zip"
rows=[]
with VerifiedFile(path,SIZE,UNIT,blocks) as reader:
    with zipfile.ZipFile(reader) as z:
        records=z.infolist()
        assert len(records)==614030
        named={}
        for ent in records:
            if Path(ent.filename).name in byname and not ent.is_dir():
                key=Path(ent.filename).name
                assert key not in named
                named[key]=ent
        assert set(named)==set(byname)
        for name,ent in named.items():
            assert 45 <= ent.file_size <= 500000
            raw=z.read(ent)
            assert zlib.crc32(raw)==ent.CRC and len(raw)==ent.file_size and png_problem(raw) is None
            with Image.open(io.BytesIO(raw)) as im:
                im.load()
                assert im.mode=="RGB" and im.size==(224,224)
            (out/name).write_bytes(raw)
            rows.append(dict(**byname[name],archive_member=ent.filename,bytes=len(raw),
                sha256=hashlib.sha256(raw).hexdigest(),zip_crc32=f"{ent.CRC:08x}"))
        assert reader.identity_unchanged()
        v=dict(archive_sha256=SHA,archive_md5=MD5,manifest_sha256=manifest_sha256,
            verified_blocks=len(reader.loaded),block_bytes=reader.bytes_read,total_png_bytes=sum(r["bytes"] for r in rows),
            source_selection_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),verified_pngs=len(rows),
            labels_added=0,fit=False,scored=False,visually_evaluated=0)
for r in rows:print("DEVILS_MEMBER",json.dumps(r,separators=(",",":")),flush=True)
txt=(json.dumps(dict(summary=v,rows=rows),indent=2)+"\n").encode()
(out/"receipt.json").write_bytes(txt)
print("DEVILS_MEMBER_SUMMARY",json.dumps(dict(**v,receipt_sha256=hashlib.sha256(txt).hexdigest()),separators=(",",":")),flush=True)
