"""A minimal reader of the 16-bit PSDs Render Studio writes (for the tests): layer names, blend keys, planes, the merged picture."""
import struct, zlib
import numpy as np

def read(path):
    b = open(path, "rb").read()
    assert b[:4] == b"8BPS" and struct.unpack(">H", b[4:6])[0] == 1
    ch, H, W, depth, mode = struct.unpack(">HIIHH", b[12:26])
    assert depth == 16 and mode == 3
    pos = 26
    for _ in range(2):                                 # colour mode data, image resources
        n = struct.unpack(">I", b[pos:pos + 4])[0]; pos += 4 + n
    n = struct.unpack(">I", b[pos:pos + 4])[0]; pos += 4
    section_end = pos + n
    pos += struct.unpack(">I", b[pos:pos + 4])[0] + 4          # layer info length 0 (the data is in Lr16)
    gm = struct.unpack(">I", b[pos:pos + 4])[0]; pos += 4 + gm
    assert b[pos:pos + 4] == b"8BIM" and b[pos + 4:pos + 8] == b"Lr16"
    size = struct.unpack(">I", b[pos + 8:pos + 12])[0]; pos += 12
    count = struct.unpack(">h", b[pos:pos + 2])[0]; pos += 2
    layers_with_alpha = count < 0
    recs = []
    for _ in range(abs(count)):
        top, left, bottom, right, nch = struct.unpack(">iiiiH", b[pos:pos + 18]); pos += 18
        chans = []
        for _c in range(nch):
            cid, ln = struct.unpack(">hI", b[pos:pos + 6]); pos += 6
            chans.append((cid, ln))
        assert b[pos:pos + 4] == b"8BIM"
        key = b[pos + 4:pos + 8].decode(); opacity, clip, flags, _ = struct.unpack(">BBBB", b[pos + 8:pos + 12]); pos += 12
        ex = struct.unpack(">I", b[pos:pos + 4])[0]; pos += 4
        extra = b[pos:pos + ex]; pos += ex
        i = 4 + 4
        i += 1 + extra[i] + (-(1 + extra[i]) % 4)
        name = None
        while i + 12 <= len(extra):
            assert extra[i:i + 4] == b"8BIM"
            tag, ln = extra[i + 4:i + 8], struct.unpack(">I", extra[i + 8:i + 12])[0]
            if tag == b"luni":
                nchar = struct.unpack(">I", extra[i + 12:i + 16])[0]
                name = extra[i + 16:i + 16 + 2 * nchar].decode("utf-16-be")
            i += 12 + ln
        recs.append(dict(name=name, mode=key, flags=flags, opacity=opacity, chans=chans, size=(H, W)))
    for r in recs:
        planes = {}
        for cid, ln in r["chans"]:
            blob = b[pos:pos + ln]; pos += ln
            if ln == 2:                                    # a folder's marker: no pixels
                continue
            assert struct.unpack(">H", blob[:2])[0] == 3
            d = np.frombuffer(zlib.decompress(blob[2:]), ">u2").reshape(H, W).astype(np.int64)
            planes[cid] = (np.cumsum(d, axis=1) & 0xFFFF).astype(np.uint16)
        r["rgb"] = np.dstack([planes[0], planes[1], planes[2]]) if 0 in planes else None
        r["alpha"] = planes.get(-1)
    pos = section_end
    assert struct.unpack(">H", b[pos:pos + 2])[0] == 0
    pos += 2
    merged = [np.frombuffer(b[pos + k * H * W * 2:pos + (k + 1) * H * W * 2], ">u2").reshape(H, W).astype(np.uint16) for k in range(ch)]
    return dict(size=(H, W), layers=recs, merged=np.dstack(merged[:3]), merged_alpha=merged[3] if ch == 4 else None)
