"""Διαβάζει πού οδηγεί μια συντόμευση (.lnk), χωρίς να την ανοίγει."""
import struct


def _text(data, at, wide):
    if wide:
        end = at
        while data[end:end + 2] not in (b"\0\0", b""):
            end += 2
        return data[at:end].decode("utf-16-le")
    return data[at:data.index(b"\0", at)].decode("mbcs")


def target(path):
    """Η πλήρης διαδρομή σε δίσκο του υπολογιστή, ή None αν οδηγεί αλλού (δίκτυο, εφαρμογή του Store, ρύθμιση)."""
    with open(path, "rb") as fp:
        data = fp.read(1 << 20)
    if data[:4] != b"L\0\0\0":
        raise ValueError("lnk")
    flags, at = struct.unpack_from("<I", data, 0x14)[0], 0x4C
    if flags & 1:
        at += 2 + struct.unpack_from("<H", data, at)[0]
    if not flags & 2:
        return None
    _, header, kind, _, local, _, suffix = struct.unpack_from("<7I", data, at)
    if not kind & 1:
        return None
    wide = header >= 0x24
    if wide:
        local, suffix = struct.unpack_from("<2I", data, at + 0x1C)
    return _text(data, at + local, wide) + _text(data, at + suffix, wide)
