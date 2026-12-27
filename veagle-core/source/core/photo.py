"""Κοινά για φωτογραφίες: στοιχεία λήψης (EXIF), ημερομηνία, ασφαλής εγγραφή εικόνας."""
import datetime
import io
import os
import uuid

import pillow_heif
from PIL import Image

from .lang import T

pillow_heif.register_heif_opener()  # από εδώ και πέρα το Image.open διαβάζει και HEIC
# Nikon, Canon, Sony, Adobe/κινητά, Fujifilm, Olympus/OM, Panasonic/Leica, Pentax, Samsung, Hasselblad, Epson, Kodak, Minolta
RAW = {".nef", ".nrw", ".cr2", ".cr3", ".arw", ".sr2", ".srf", ".dng", ".raf", ".orf", ".rw2", ".rwl", ".pef", ".srw", ".3fr", ".erf", ".kdc", ".dcr", ".mrw"}
HEIC = {".heic", ".heif"}
PHOTOS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff"} | RAW | HEIC
SIDECARS = {".xmp", ".aae", ".mov"}  # μένουν με τη φωτογραφία: ρυθμίσεις, διορθώσεις iPhone, Live Photo
EXIF_IFD, GPS_IFD = 0x8769, 0x8825
ORIENTATION = 0x0112
# Από το πρώτο επίπεδο κρατάμε μόνο όσα περιγράφουν τη λήψη, όχι τη δομή του αρχικού.
KEEP_BASE = (0x010E, 0x010F, 0x0110, 0x0131, 0x0132, 0x013B, 0x8298)
DROP_EXIF = {0x927C, 0xA005, 0xA002, 0xA003, 0xA302, 0xA300, 0xA301}


def _read_tiff_exif(fp):
    exif = Image.Exif()
    exif.load_from_fp(fp)
    return exif


def _nikon_lens(maker_note):
    """Ο φακός στις παλιότερες Nikon υπάρχει μόνο μέσα στο MakerNote (πεδίο 0x0084)."""
    if not maker_note or not maker_note.startswith(b"Nikon\0"):
        return None
    try:
        lens = _read_tiff_exif(io.BytesIO(maker_note[10:])).get(0x0084)
        if lens and len(lens) == 4 and float(lens[0]) > 0:
            return lens
    except Exception:
        pass
    return None


def _lens_name(lens):
    a, b, c, d = (float(x) for x in lens)
    focal = f"{a:g}mm" if a == b else f"{a:g}-{b:g}mm"
    if c <= 0:
        return focal
    return f"{focal} f/{c:g}" if c == d or d <= 0 else f"{focal} f/{c:g}-{d:g}"


def _tiff_parts(fp):
    src = _read_tiff_exif(fp)
    base, sub, gps = dict(src), dict(src.get_ifd(EXIF_IFD)), dict(src.get_ifd(GPS_IFD))
    if 0x9003 not in sub and base.get(0x9003):
        sub[0x9003] = base[0x9003]
    return base, sub, gps


def _image_parts(im):
    exif = im.getexif()
    return dict(exif), dict(exif.get_ifd(EXIF_IFD)), dict(exif.get_ifd(GPS_IFD))


def _cr3_parts(head):
    """Canon CR3: τρία μικρά TIFF, για τη μηχανή (CMT1), τη λήψη (CMT2) και την τοποθεσία (CMT4)."""
    parts = []
    for name in (b"CMT1", b"CMT2", b"CMT4"):
        at = head.find(name)
        size = int.from_bytes(head[at - 4:at], "big") if at >= 4 else 0
        parts.append(dict(_read_tiff_exif(io.BytesIO(head[at + 4:at - 4 + size]))) if size > 16 else {})
    return tuple(parts)


def _own_parts(path):
    with open(path, "rb") as fp:
        head = fp.read(1 << 20)
        if head[4:12] == b"ftypcrx ":
            return _cr3_parts(head)
        if head.startswith(b"FUJIFILM"):  # η Fuji κρατά τα στοιχεία στο JPG που έχει μέσα το RAF
            start, size = (int.from_bytes(head[i:i + 4], "big") for i in (84, 88))
            fp.seek(start)
            with Image.open(io.BytesIO(fp.read(size))) as im:
                return _image_parts(im)
        fp.seek(0)
        if head[:4] in (b"IIRO", b"IIRS", b"IIU\0"):  # Olympus, Panasonic: κανονικό TIFF με δική του υπογραφή
            return _tiff_parts(io.BytesIO(b"II*\0" + fp.read()[4:]))
        return _tiff_parts(fp)


def _raw_parts(path):
    """Στοιχεία (μηχανή, λήψη, τοποθεσία) από RAW κάθε μάρκας. Αν λείπει η ημερομηνία, δοκιμάζει το JPG που έχει μέσα του."""
    try:
        parts = _own_parts(path)
        if _parse_date(parts[1].get(0x9003)):
            return parts
    except Exception:
        parts = None
    try:
        import rawpy
        with rawpy.imread(path) as raw:
            thumb = raw.extract_thumb()
        if thumb.format == rawpy.ThumbFormat.JPEG:
            with Image.open(io.BytesIO(thumb.data)) as im:
                inner = _image_parts(im)
            if parts is None or _parse_date(inner[1].get(0x9003)):
                return inner
    except Exception:
        pass
    if parts is None:
        raise ValueError(T("δεν βρέθηκαν στοιχεία λήψης"))
    return parts


def _clean_exif(base, sub, gps):
    """Έτοιμα για JPG: μόνο όσα περιγράφουν τη λήψη, μαζί με την τοποθεσία αν υπάρχει."""
    out = Image.Exif()
    for key in KEEP_BASE:
        value = base.get(key)
        if isinstance(value, str):
            value = value.strip(" \0")
        if value not in (None, ""):
            out[key] = value
    out[ORIENTATION] = 1  # η εικόνα έχει ήδη γυρίσει σωστά
    target = out.get_ifd(EXIF_IFD)
    target.update({k: v for k, v in sub.items() if k not in DROP_EXIF})
    lens = _nikon_lens(sub.get(0x927C))
    if lens:
        target.setdefault(0xA432, lens)
        target.setdefault(0xA434, _lens_name(lens))
    if len(gps) > 1:  # σκέτη «έκδοση GPS» σημαίνει ότι δεν υπάρχει τοποθεσία
        out.get_ifd(GPS_IFD).update(gps)
    return out


def exif_from_raw(path):
    return _clean_exif(*_raw_parts(path))


def exif_from_image(im):
    return _clean_exif(*_image_parts(im))


def _parse_date(value):
    try:
        if isinstance(value, bytes):
            value = value.decode("ascii", "ignore")
        date = datetime.datetime.strptime(str(value).strip(" \0")[:19], "%Y:%m:%d %H:%M:%S")
        return date if date.year >= 1990 else None
    except (ValueError, TypeError):
        return None


def taken_at(path):
    """Η ημερομηνία λήψης που έγραψε η μηχανή, ή None."""
    try:
        if os.path.splitext(path)[1].lower() in RAW:
            base, sub, _ = _raw_parts(path)
        else:
            with Image.open(path) as im:
                base, sub, _ = _image_parts(im)
    except Exception:
        return None
    for value in (sub.get(0x9003), base.get(0x9003), sub.get(0x9004)):
        date = _parse_date(value)
        if date:
            return date
    return None


def scan(folder):
    return [e for e in os.scandir(folder) if e.is_file() and os.path.splitext(e.name)[1].lower() in PHOTOS]


def dated_groups(folder, fallback):
    """Ομάδες (ημερομηνία, όνομα, σίγουρη, αρχεία) και όσα δεν έχουν ημερομηνία.

    Αρχεία με το ίδιο όνομα (DSC_1.NEF + DSC_1.JPG + DSC_1.xmp) είναι η ίδια φωτογραφία: μένουν μαζί.
    """
    groups = {}
    for e in os.scandir(folder):
        stem, ext = os.path.splitext(e.name)
        if e.is_file() and ext.lower() in PHOTOS | SIDECARS:
            groups.setdefault(stem.lower(), []).append(e)
    found, skipped = [], []
    for files in groups.values():
        photos = sorted((e for e in files if os.path.splitext(e.name)[1].lower() in PHOTOS), key=lambda e: e.name.lower())
        if not photos:
            continue
        when, sure = next(((d, True) for d in (taken_at(e.path) for e in photos) if d), (None, False))
        if not when and fallback == "file":
            when = datetime.datetime.fromtimestamp(min(os.stat(e.path).st_mtime for e in photos))
        if not when:
            skipped += [{"name": e.name, "why": T("δεν βρέθηκε ημερομηνία")} for e in photos]
        else:
            found.append((when, photos[0].name.lower(), sure, photos + [e for e in files if e not in photos]))
    return found, skipped


def check_image(path, size):
    """Διαβάζει ΟΛΗ την εικόνα. Το verify() του Pillow περνά και μισογραμμένα JPG."""
    with Image.open(path) as im:
        im.load()
        if im.size != size:
            raise RuntimeError(T("το νέο αρχείο δεν έχει τις σωστές διαστάσεις"))


def save_checked(image, dst, fmt, **options):
    """Γράφει σε προσωρινό αρχείο, το ελέγχει και μόνο τότε του δίνει το τελικό όνομα.

    Το os.rename στα Windows αρνείται αν υπάρχει ήδη το dst, άρα δεν αντικαθιστά ποτέ.
    """
    tmp = os.path.join(os.path.dirname(dst), f".nexus-{uuid.uuid4().hex}.part")
    try:
        with open(tmp, "xb") as fp:
            image.save(fp, fmt, **options)
            fp.flush()
            os.fsync(fp.fileno())
        check_image(tmp, image.size)
        os.rename(tmp, dst)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
