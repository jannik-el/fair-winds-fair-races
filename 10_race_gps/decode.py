"""Decode a YB Tracking AllPositions3 binary file into {team_id: [(unix_time, lat, lon), ...]}."""
import struct

def decode(buf):
    flags = buf[0]
    has_alt, has_dtf, has_lap, has_pc = flags & 1, flags & 2, flags & 4, flags & 8
    ref = struct.unpack_from(">I", buf, 1)[0]
    off, teams = 5, {}
    while off < len(buf):
        tid, n = struct.unpack_from(">HH", buf, off); off += 4
        pts, prev = [], None
        for _ in range(n):
            if buf[off] & 0x80:
                b, c, d = struct.unpack_from(">Hhh", buf, off); off += 6
                if has_alt: off += 2
                if has_dtf:
                    off += 2
                    if has_lap: off += 1
                if has_pc: off += 2
                cur = (prev[0] - (b & 0x7FFF), prev[1] + c, prev[2] + d)
            else:
                e, f, g = struct.unpack_from(">Iii", buf, off); off += 12
                if has_alt: off += 2
                if has_dtf:
                    off += 4
                    if has_lap: off += 1
                if has_pc: off += 4
                cur = (ref + e, f, g)
            pts.append(cur); prev = cur
        teams[tid] = [(t, la / 1e5, lo / 1e5) for t, la, lo in pts]
    return teams
