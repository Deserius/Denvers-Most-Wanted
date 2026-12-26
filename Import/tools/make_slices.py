#!/usr/bin/env python3
"""Split a PBF into K slice files over WAY blobs only (classified by
decompressing each data blob's first PrimitiveBlock group).
Slice = original header record + contiguous way-blob records."""
import os
import struct
import sys
import zlib

PBF = "/tmp/colorado-latest.osm.pbf"
OUTDIR = "/tmp/slices"
K = int(sys.argv[1]) if len(sys.argv) > 1 else 8


def varint_at(buf, i):
    val = 0
    shift = 0
    n = 0
    while True:
        x = buf[i + n]
        val |= (x & 0x7F) << shift
        n += 1
        if not (x & 0x80):
            return val, n
        shift += 7


def fields(buf):
    i = 0
    while i < len(buf):
        tag, n = varint_at(buf, i)
        i += n
        field, wire = tag >> 3, tag & 7
        if wire == 2:
            ln, n2 = varint_at(buf, i)
            i += n2
            yield field, wire, buf[i:i + ln]
            i += ln
        elif wire == 0:
            v, n2 = varint_at(buf, i)
            i += n2
            yield field, wire, v
        elif wire == 5:
            i += 4
            yield field, wire, None
        elif wire == 1:
            i += 8
            yield field, wire, None
        else:
            break


def read_varint(f):
    val = 0
    shift = 0
    while True:
        b = f.read(1)
        if not b:
            raise EOFError
        x = b[0]
        val |= (x & 0x7F) << shift
        if not (x & 0x80):
            return val
        shift += 7


def blob_kind(rec_bytes):
    """rec_bytes = full record (hlen+hdr+blen+blob). Return 'way'/'node'/'relation'/other."""
    try:
        hlen, n = varint_at(rec_bytes, 0)
        i = n + hlen
        blob = rec_bytes[i:]
        data = None
        for f, w, v in fields(blob):
            if f == 3 and w == 2:
                data = zlib.decompress(v)
                break
            if f == 1 and w == 2:
                data = v
                break
        if data is None:
            return "unknown"
        for f, w, v in fields(data):
            if f == 2 and w == 2:  # first primitivegroup
                kinds = {ff for ff, _ww, _vv in fields(v)}
                if 3 in kinds:
                    return "way"
                if 1 in kinds or 2 in kinds:
                    return "node"
                if 4 in kinds:
                    return "relation"
                return "unknown"
        return "unknown"
    except Exception:
        return "unknown"


def main():
    os.makedirs(OUTDIR, exist_ok=True)
    f = open(PBF, "rb")
    head = f.read(64)
    header_start = None
    for off in range(0, 9):
        try:
            hlen, vn = varint_at(head, off)
            if hlen <= 0 or hlen > 1000:
                continue
            typ = None
            for ff, ww, vv in fields(head[off + vn: off + vn + hlen]):
                if ff == 1 and ww == 2:
                    typ = vv.decode("utf-8", "replace")
            if typ == "OSMHeader":
                header_start = off
                break
        except Exception:
            continue
    if header_start is None:
        raise SystemExit("could not locate OSMHeader record in first bytes")
    print("header record starts at offset", header_start)
    f.seek(header_start)
    header_end = None
    records = []  # (start,end,type)
    while True:
        start = f.tell()
        try:
            hlen = read_varint(f)
        except EOFError:
            break
        hmsg = f.read(hlen)
        typ = None
        ds = 0
        for ff, ww, vv in fields(hmsg):
            if ff == 1 and ww == 2:
                typ = vv.decode("utf-8", "replace")
            elif ff == 3 and ww == 0:
                ds = vv
        f.seek(ds, 1)
        end = f.tell()
        if header_end is None and typ == "OSMHeader":
            header_end = end
        if typ == "OSMData":
            records.append((start, end))
    f.close()
    print("header bytes:", header_end, "data blobs:", len(records))
    if header_end is None:
        raise SystemExit("no OSMHeader")

    src = open(PBF, "rb")
    way_blobs = []
    counts = {}
    for idx, (s, e) in enumerate(records):
        src.seek(s)
        kind = blob_kind(src.read(e - s))
        counts[kind] = counts.get(kind, 0) + 1
        if kind == "way":
            way_blobs.append((s, e))
        if (idx + 1) % 2000 == 0:
            print("  classified %d/%d ..." % (idx + 1, len(records)), flush=True)
    print("blob kinds:", counts)
    print("way blobs:", len(way_blobs), "MB:", round(sum(e - s for s, e in way_blobs) / 1048576, 1))
    if not way_blobs:
        raise SystemExit("no way blobs classified")

    total = sum(e - s for s, e in way_blobs)
    target = total / K
    groups, cur, acc = [], [], 0
    for (s, e) in way_blobs:
        cur.append((s, e))
        acc += e - s
        if acc >= target and len(groups) < K - 1:
            groups.append(cur)
            cur, acc = [], 0
    if cur:
        groups.append(cur)
    print("slices:", len(groups))
    def reframed(s, e):
        src.seek(s)
        raw = src.read(e - s)
        hlen, n = varint_at(raw, 0)
        return struct.pack(">I", hlen) + raw[n:]

    for gi, grp in enumerate(groups):
        path = os.path.join(OUTDIR, "slice_%02d.osm.pbf" % gi)
        with open(path, "wb") as out:
            out.write(reframed(header_start, header_end))
            for (s, e) in grp:
                out.write(reframed(s, e))
        print("slice_%02d: %d way-blobs %.1f MB -> %s" % (gi, len(grp), sum(e - s for s, e in grp) / 1048576, path))
    src.close()


if __name__ == "__main__":
    main()
