"""Read a cached file only through validated, immutable blocks."""
from collections import OrderedDict
import hashlib
import io
import os
import re
import stat

class BlockMismatch(OSError):
    def __init__(self, index, size, actual_size, expected_hash, actual_hash):
        self.receipt = dict(index=index, expected_size=size, actual_size=actual_size,
                            expected_sha256=expected_hash, actual_sha256=actual_hash)
        super().__init__(f"Archive block {index} failed SHA-256 or length validation")

def parse_manifest(data, size, unit, anchors=None):
    if size <= 0 or unit <= 0 or not data.endswith(b"\n"):
        raise ValueError("Invalid size, unit, or manifest termination")
    lines = data[:-1].split(b"\n")
    if len(lines) != (size+unit-1)//unit:
        raise ValueError("Manifest does not cover the expected archive length")
    hashes = []
    for index, line in enumerate(lines):
        m = re.fullmatch(rb"(0|[1-9][0-9]*)\t([0-9a-f]{64})",line)
        if m is None or int(m[1]) != index:
            raise ValueError("Malformed or noncontiguous manifest")
        hashes.append(m[2].decode("ascii"))
    for index, sha in (anchors or {}).items():
        if index not in range(len(hashes)) or hashes[index] != sha:
            raise ValueError("Manifest does not match trusted reference block")
    return tuple(hashes)

def identity(s):
    return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns)

class VerifiedFile(io.RawIOBase):
    def __init__(self,path,size,unit,hashes,cache_blocks=4):
        super().__init__()
        if size<=0 or unit<=0 or len(hashes)!=(size+unit-1)//unit or not 1<=cache_blocks<=8:
            raise ValueError("Invalid verified reader settings")
        self.path=path
        self.size,self.unit,self.hashes,self.limit=size,unit,hashes,cache_blocks
        self.cache=OrderedDict()
        self.loaded=set()
        self.failure=None
        self.loads=self.bytes_read=self.pos=0
        self.f=path.open("rb", buffering=0)
        s=os.fstat(self.f.fileno())
        self.key=identity(s)
        if s.st_size != size or not stat.S_ISREG(s.st_mode) or not self.identity_unchanged():
            self.close()
            raise ValueError("Unexpected archive file type, identity or length")

    def identity_unchanged(self):
        return identity(os.fstat(self.f.fileno()))==self.key==identity(self.path.stat())

    def readable(self):
        return True
    def seekable(self):
        return True
    def tell(self):
        if self.closed: raise ValueError("Closed archive")
        return self.pos
    def seek(self, offset, whence=0):
        if self.closed: raise ValueError("Closed archive")
        bases={0:0,1:self.pos,2:self.size}
        if whence not in bases: raise ValueError("Invalid seek origin")
        pos=bases[whence]+offset
        if pos<0: raise OSError("Attempt to seek before file start")
        self.pos=pos
        return pos

    def _verified_block(self, index):
        if self.failure is not None:
            raise self.failure
        if index in self.cache:
            self.cache.move_to_end(index)
            return self.cache[index]
        off=index*self.unit
        n=min(self.unit,self.size-off)
        buf=os.pread(self.f.fileno(),n,off)
        self.loads+=1
        self.bytes_read+=len(buf)
        sha=hashlib.sha256(buf).hexdigest()
        if len(buf)!=n or sha!=self.hashes[index]:
            self.failure=BlockMismatch(index,n,len(buf),self.hashes[index],sha)
            raise self.failure
        self.loaded.add(index)
        self.cache[index]=buf
        if len(self.cache)>self.limit:
            self.cache.popitem(last=False)
        return buf

    def read(self,size=-1):
        if self.closed: raise ValueError("Closed archive")
        end=self.size if size is None or size<0 else min(self.size,self.pos+size)
        # ZIP reads the central directory as one blob. Reject unexpected unbounded
        # requests without allocating 40.8 GB; fail closed if it exceeds the configured bound.
        if end-self.pos>256*1024**2:
            raise ValueError("ZIP parser exceeded verified read size cap")
        pos=self.pos
        out=[]
        while pos<end:
            idx,offset=divmod(pos,self.unit)
            buf=self._verified_block(idx)
            n=min(end-pos,len(buf)-offset)
            out.append(buf[offset:offset+n])
            pos+=n
        self.pos=pos
        return b"".join(out)

    def readinto(self,b):
        v=memoryview(b).cast("B")
        data=self.read(len(v))
        v[:len(data)]=data
        return len(data)

    def close(self):
        if hasattr(self,"f"):
            self.f.close()
        if hasattr(self,"cache"):
            self.cache.clear()
        super().close()
