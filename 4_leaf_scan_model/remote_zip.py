"""Read single files out of a big zip on a web server without downloading the whole zip (8 Dec 2026).

A zip keeps its table of contents at the end, so Python's zipfile can list it and pull out single photos if it can
jump around in the file. RemoteFile does that jumping with HTTP "Range" requests (the server sends only the bytes
asked for). Used for the PlantCity set (Mendeley), whose tomato photos sit inside 7 GB of zips with 11 other crops.

    from remote_zip import RemoteFile
    z = zipfile.ZipFile(RemoteFile(url, size))
"""
import io
import time
import urllib.request

UA = "leaf-scan-test/0.1 (educational test)"


class RemoteFile(io.RawIOBase):
    def __init__(self, url: str, size: int, block: int = 1 << 20):
        self.url, self.size, self.pos, self.block = url, size, 0, block
        self.cache_start, self.cache = -1, b""
        self.requests = 0

    def readable(self):
        return True

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=io.SEEK_SET):
        self.pos = {io.SEEK_SET: offset, io.SEEK_CUR: self.pos + offset, io.SEEK_END: self.size + offset}[whence]
        return self.pos

    def _get(self, start: int, end: int) -> bytes:
        for attempt in range(5):
            try:
                req = urllib.request.Request(self.url, headers={"User-Agent": UA, "Range": f"bytes={start}-{end}"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    if r.status != 206:
                        raise OSError(f"server ignored the range request (status {r.status})")
                    self.requests += 1
                    return r.read()
            except Exception:  # noqa: BLE001 - network hiccup: wait and try again
                if attempt == 4:
                    raise
                time.sleep(3 * (attempt + 1))
        return b""

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        n = min(n, self.size - self.pos)
        if n <= 0:
            return b""
        start = self.pos
        if not (self.cache_start <= start and start + n <= self.cache_start + len(self.cache)):
            end = min(self.size - 1, start + max(n, self.block) - 1)
            self.cache_start, self.cache = start, self._get(start, end)
        off = start - self.cache_start
        out = self.cache[off:off + n]
        self.pos += len(out)
        return out

    def readinto(self, b):
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)
