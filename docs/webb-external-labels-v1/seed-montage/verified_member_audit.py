"""Use a pinned full-pass artifact to validate every byte handed to zipfile."""
import argparse, hashlib, io, json, struct, time, zipfile, zlib
from collections import Counter
from pathlib import Path, PurePosixPath
from verified_reader import VerifiedFile, parse_manifest

SIZE=40792004415
UNIT=16777216
TAIL=6592319
N_BLOCKS=2432
SHA="1433fc5ce2c9c6a30a3fa728fb4f9e93aea3b44c30b0b8799741be3a6a61eb4d"
MD5="4c43d1b50c308eb9ff18a00882977ffa"
ZIP_SHA="f972e8ba7922ee71465e5bcf6feec52aadd8141185fe1bae7397bf37cbe4621c"
ANCHORS={1416:"1518a4e9c561ea43dbdd1ff3948b692bc2a10242ede27446977a9d7fc8f8d187",
1852:"220d53f9cb3681e5821ecda5da14b12451085d128493d194c0bb35c3d1ec0a1b",
1898:"b5261248e99669084d176f8d7482636fdfaba27a1ffd4b877dcdd7f0a52ad246"}
SIG=b"\x89PNG\r\n\x1a\n"
END=b"\x00\x00\x00\x00IEND\xaeB\x60\x82"

def manifest_for_release(artifact):
    if not 0<artifact.stat().st_size<=512*1024:
        raise ValueError("Unexpected manifest artifact size")
    data=artifact.read_bytes()
    if hashlib.sha256(data).hexdigest()!=ZIP_SHA:
        raise ValueError("Manifest artifact ZIP SHA-256 mismatch")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        info=z.infolist()
        if len(info)!=2 or {x.filename for x in info}!={"shared-stream.json","block-sha256.tsv"} or any(x.file_size>256*1024 for x in info):
            raise ValueError("Unexpected manifest artifact members")
        receipt=json.loads(z.read("shared-stream.json"))
        manifest=z.read("block-sha256.tsv")
    digests={"sha256":SHA,"md5":MD5}
    if (receipt["bytes_read"]!=SIZE or receipt["block_size"]!=UNIT or receipt["blocks"]!=N_BLOCKS
            or receipt["bytes_sent"]!={"sha256":SIZE,"md5":SIZE}
            or any(receipt[k]!=digests for k in ("python_digests","gnu_stdin_digests","expected_digests"))
            or receipt["file_identity_unchanged"] is not True or receipt["implementations_agree"] is not True
            or receipt["pass_matches_reference"] is not True or receipt["archive_released"] is not False
            or receipt["zip_members_opened"]!=0 or receipt["cache_writes"]!=0
            or {r["block"]:r["sha256"] for r in receipt["independent_range_checks"] if r["match"] is True}!=ANCHORS
            or SIZE-(N_BLOCKS-1)*UNIT!=TAIL):
        raise ValueError("Manifest parent receipt does not match verified full pass")
    return parse_manifest(manifest,SIZE,UNIT,ANCHORS), hashlib.sha256(manifest).hexdigest()

def png_problem(raw):
    if len(raw)<45: return "png_too_short"
    if raw[:8]!=SIG: return "png_signature"
    if raw[8:16]!=b"\x00\x00\x00\rIHDR": return "png_first_ihdr"
    if not raw.endswith(END): return "png_terminal_iend"
    if zlib.crc32(raw[12:29])!=int.from_bytes(raw[29:33],"big"): return "png_ihdr_crc"
    if struct.unpack(">IIBBBBB",raw[16:29])!=(224,224,8,2,0,0,0): return "png_header_format"
    return None

def audit(path,size,unit,hashes,expected_n,expected_directories,progress=False):
    entered=time.monotonic()
    failures=[]; duplicate_groups={}; prefixes=Counter(); first={}; structural_ok=attempted=listed=0
    raw_bytes=0; terminated=None; stable=False; archive_blocks=None
    try:
        with VerifiedFile(path,size,unit,hashes) as reader:
            try:
                with zipfile.ZipFile(reader) as z:
                    infos=z.infolist()
                    members=sorted((i for i in infos if not i.is_dir()),key=lambda i:i.header_offset)
                    listed=len(members)
                    if listed!=expected_n or len(infos)-listed!=expected_directories or len({i.filename for i in members})!=listed:
                        raise ValueError("unexpected_member_counts_or_duplicate_names")
                    for i in members:
                        attempted+=1
                        name=PurePosixPath(i.filename)
                        err=None
                        if name.suffix.lower()!=".png" or name.is_absolute() or ".." in name.parts or not 0<i.file_size<=16*1024**2:
                            err="zip_member_type_size_or_name"
                        else:
                            try:
                                raw=z.read(i)
                            except zipfile.BadZipFile as e:
                                if reader.failure is not None: raise reader.failure
                                err="zip_member_crc" if str(e).startswith("Bad CRC-32") else "zip_member_format"
                            except zlib.error:
                                err="zip_member_deflate"
                            except (EOFError,NotImplementedError,RuntimeError,ValueError):
                                err="zip_member_read_error"
                            else:
                                if len(raw)!=i.file_size:
                                    err="zip_member_length"
                                else:
                                    err=png_problem(raw)
                                if err is None:
                                    digest=hashlib.sha256(raw).digest()
                                    if digest in first:
                                        duplicate_groups.setdefault(digest,[first[digest]]).append(i.filename)
                                    else: first[digest]=i.filename
                                    structural_ok+=1; raw_bytes+=len(raw)
                                    prefixes[name.name.split("_",1)[0].lower()]+=1
                        if err is not None:
                            failures.append(dict(name=i.filename,header_offset=i.header_offset,
                                stored_size=i.compress_size,uncompressed_size=i.file_size,stage=err))
                            if len(failures)>=128:
                                terminated=dict(stage="member_exception_limit",at_member=i.filename)
                                break
                        if progress and attempted%50000==0:
                            print(f"{attempted}/{expected_n} member reads attempted; {len(failures)} structural failures",flush=True)
            except Exception as e:
                terminated=dict(stage="zip_parser_or_member_loop",error_type=type(e).__name__)
            finally:
                if reader.failure is not None:
                    terminated=dict(stage="input_block_verification", block=reader.failure.receipt)
                try: stable=reader.identity_unchanged()
                except OSError: stable=False
                archive_blocks=dict(unique_blocks_verified=len(reader.loaded),read_attempts=reader.loads,
                    input_bytes_read=reader.bytes_read,total_manifest_blocks=len(hashes))
    except (OSError,ValueError) as e:
        terminated=dict(stage="input_file_open_or_identity",error_type=type(e).__name__)
    return dict(complete=attempted==listed==expected_n and terminated is None and stable,
                structurally_verified=structural_ok==expected_n and terminated is None and stable,
                members_listed=listed,members_attempted=attempted,structural_passed=structural_ok,
                input_bytes=size,uncompressed_bytes_of_passing_members=raw_bytes,
                filename_prefixes_of_passing_members=dict(prefixes),
                file_identity_unchanged=stable,archive_blocks=archive_blocks,terminated=terminated,
                member_errors=failures,distinct_png_sha256=len(first),
                duplicate_groups=[dict(sha256=k.hex(),members=v) for k,v in duplicate_groups.items()],
                elapsed_seconds=round(time.monotonic()-entered,2),
                cache_writes=0,extracted_files=0,decoded_pixel_arrays=0,labels_created=0,
                model_fits=0,new_scores=0,archive_released=False)

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("artifact", type=Path)
    parser.add_argument("out", type=Path)
    args=parser.parse_args()
    hashes,manifest_sha256=manifest_for_release(args.artifact)
    path=Path.home()/".cache"/"gravscope-prep"/"dima-19147582-v1"/"training_images.zip"
    receipt=audit(path,SIZE,UNIT,hashes,614029,1,True)
    receipt.update(manifest_sha256=manifest_sha256,manifest_artifact_sha256=ZIP_SHA,
                   pinned_whole_archive_sha256=SHA,final_block_bytes=TAIL)
    text=json.dumps(receipt,indent=2)+"\n"
    args.out.write_text(text)
    print(text,flush=True)
    return 0 if receipt["structurally_verified"] else 5

if __name__=="__main__":
    raise SystemExit(main())
