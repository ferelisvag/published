"""Καθαρά αντίγραφα χωρίς να ξανασυμπιεστεί η εικόνα: αφαιρούνται μόνο τα τμήματα με τα στοιχεία."""
import os
import struct
import uuid
import zlib

from PIL import Image

from core import moves, photo
from core.lang import T, existing

TYPES = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP"}
OTHER = {".tif", ".tiff", ".gif"} | photo.RAW | photo.HEIC
NAMES = {"all": "Χωρίς στοιχεία", "gps": "Χωρίς τοποθεσία"}


def scan(folder):
    return [e for e in moves.files(folder) if os.path.splitext(e.name)[1].lower() in TYPES]


def _exif(im, mode):
    """Νέα στοιχεία: στο «all» μόνο η περιστροφή, στο «gps» όλα εκτός από τοποθεσία."""
    old, new = im.getexif(), Image.Exif()
    if mode == "all":
        if old.get(photo.ORIENTATION, 1) != 1:
            new[photo.ORIENTATION] = old[photo.ORIENTATION]
    else:
        for key in (*photo.KEEP_BASE, photo.ORIENTATION):
            if key in old:
                new[key] = old[key]
        sub = {k: v for k, v in old.get_ifd(photo.EXIF_IFD).items() if k not in (0x927C, 0xA005, 0x9286)}
        if sub:
            new.get_ifd(photo.EXIF_IFD).update(sub)
    return new.tobytes() if len(new) or new.get_ifd(photo.EXIF_IFD) else b""


def _jpeg(data, exif):
    out, i, first = bytearray(b"\xff\xd8"), 2, True
    if exif:
        exif = exif if exif.startswith(b"Exif\0\0") else b"Exif\0\0" + exif
        out += b"\xff\xe1" + struct.pack(">H", len(exif) + 2) + exif
    while True:
        if data[i] != 0xFF:
            raise ValueError(T("το αρχείο φαίνεται χαλασμένο"))
        while data[i + 1] == 0xFF:
            i += 1
        marker = data[i + 1]
        if marker == 0xD9:  # ό,τι υπάρχει μετά το τέλος της εικόνας (βίντεο, δεύτερη εικόνα) δεν αντιγράφεται
            return bytes(out + b"\xff\xd9")
        size = struct.unpack(">H", data[i + 2:i + 4])[0]
        body = data[i + 4:i + 2 + size]
        keep = not (0xE0 <= marker <= 0xEF or marker == 0xFE) or marker == 0xE0 and body.startswith(b"JFIF\0") \
            or marker == 0xE2 and body.startswith(b"ICC_PROFILE\0") or marker == 0xEE and body.startswith(b"Adobe")
        if keep:
            out += data[i:i + 2 + size]
        i += 2 + size
        if marker == 0xDA:
            start = i
            while not (data[i] == 0xFF and data[i + 1] != 0 and data[i + 1] != 0xFF and not 0xD0 <= data[i + 1] <= 0xD7):
                i = data.index(b"\xff", i + 1)
            out += data[start:i]


def _png(data, exif):
    out, i = bytearray(data[:8]), 8
    while i < len(data):
        size, kind = struct.unpack(">I4s", data[i:i + 8])
        if kind not in (b"eXIf", b"tEXt", b"zTXt", b"iTXt", b"tIME"):
            out += data[i:i + 12 + size]
        if kind == b"IHDR" and exif:
            body = b"eXIf" + exif.removeprefix(b"Exif\0\0")
            out += struct.pack(">I", len(body) - 4) + body + struct.pack(">I", zlib.crc32(body))
        i += 12 + size
        if kind == b"IEND":
            break
    return bytes(out)


def _webp(data, exif):
    out, i, end = bytearray(), 12, 8 + struct.unpack("<I", data[4:8])[0]
    while i < min(end, len(data)):
        kind, size = struct.unpack("<4sI", data[i:i + 8])
        chunk = bytearray(data[i:i + 8 + size + size % 2])
        if kind == b"VP8X":
            chunk[8] = chunk[8] & ~0x0C | (0x08 if exif else 0)
        if kind in (b"VP8X", b"VP8 ", b"VP8L", b"ALPH", b"ANIM", b"ANMF", b"ICCP"):
            out += chunk
        i += len(chunk)
    if exif and out.startswith(b"VP8X"):
        body = exif.removeprefix(b"Exif\0\0")
        out += struct.pack("<4sI", b"EXIF", len(body)) + body + b"\0" * (len(body) % 2)
    return b"RIFF" + struct.pack("<I", len(out) + 4) + b"WEBP" + bytes(out)


def preview(folder, options):
    name = existing(folder, NAMES[options["mode"]])
    out_dir = os.path.join(folder, name)
    items, located = [], 0
    skipped = [{"name": e.name, "why": T("μένει με τα στοιχεία του. ") + (
        T("Κάν' το πρώτα JPG με την κάρτα «Φωτογραφίες σε JPG»") if os.path.splitext(e.name)[1].lower() in photo.RAW | photo.HEIC else T("Αυτό το είδος αρχείου δεν καθαρίζεται ακόμα"))} for e in moves.files(folder)
               if os.path.splitext(e.name)[1].lower() in OTHER]
    for e in sorted(scan(folder), key=lambda e: moves.key(e.name)):
        try:
            with Image.open(e.path) as im:
                if im.format not in ("JPEG", "MPO", "PNG", "WEBP"):
                    raise ValueError
                gps = len(im.getexif().get_ifd(photo.GPS_IFD)) > 1
        except Exception:
            skipped.append({"name": e.name, "why": T("το αρχείο δεν διαβάζεται")})
            continue
        dst = os.path.join(out_dir, e.name)
        if os.path.exists(dst):
            skipped.append({"name": e.name, "why": T("υπάρχει ήδη στον νέο φάκελο")})
            continue
        located += gps
        items.append({"name": e.name, "src": e.path, "dst": dst, "stamp": moves.stamp(e.path)})
    n = len(items)
    return {"items": items, "skipped": skipped, "out_dir": out_dir, "open": out_dir, "mode": options["mode"], "confirm": None,
            "summary": [[T("Θα φτιαχτούν"), T(t"{n} καθαρά αντίγραφα") if n != 1 else T("1 καθαρό αντίγραφο")],
                        [T("Γράφουν τοποθεσία"), T(t"{located} από τις {n}")],
                        [T("Τι φεύγει"), T("Τοποθεσία, ημερομηνία, μηχανή, όνομα και σχόλια") if options["mode"] == "all" else T("Η τοποθεσία, οι λεζάντες και οι λέξεις-κλειδιά")],
                        [T("Ποιότητα"), T("Ακριβώς ίδια")],
                        [T("Θα γραφτούν"), T(t"Στον φάκελο «{name}»")], [T("Οι αρχικές φωτογραφίες"), T("Μένουν όπως είναι, με τα στοιχεία τους")]],
            "warnings": [T("Στείλε τα αντίγραφα από τον νέο φάκελο, όχι τις αρχικές. Ό,τι φαίνεται μέσα στην εικόνα, όπως μια πινακίδα, δεν αλλάζει.")] if n else [],
            "run_label": T(t"Φτιάξε {n} καθαρά αντίγραφα") if n != 1 else T("Φτιάξε 1 καθαρό αντίγραφο")}


def prepare(plan, job):
    os.makedirs(plan["out_dir"], exist_ok=True)


def run(item, plan, job):
    with open(item["src"], "rb") as fp:
        data = fp.read()
    with Image.open(item["src"]) as im:
        kind, exif = im.format, _exif(im, plan["mode"])
        im.seek(0)
        before = (im.size, im.mode, im.tobytes())
    try:
        clean = {"PNG": _png, "WEBP": _webp}.get(kind, _jpeg)(data, exif)
    except (IndexError, struct.error):
        raise ValueError(T("το αρχείο φαίνεται χαλασμένο"))
    tmp = os.path.join(plan["out_dir"], f".nexus-{uuid.uuid4().hex}.part")
    try:
        with open(tmp, "xb") as fp:
            fp.write(clean)
            fp.flush()
            os.fsync(fp.fileno())
        with Image.open(tmp) as im:
            if (im.size, im.mode, im.tobytes()) != before:
                raise RuntimeError(T("το αντίγραφο δεν βγήκε ίδιο με την αρχική"))
            left = im.getexif()
            if left.get_ifd(photo.GPS_IFD) or plan["mode"] == "all" and set(left) - {photo.ORIENTATION} or b"GPSLatitude" in clean:
                raise RuntimeError(T("δεν καθαρίστηκαν όλα τα στοιχεία"))
        os.rename(tmp, item["dst"])
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return T("καθαρό αντίγραφο")
