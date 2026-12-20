import os

from PIL import Image, ImageOps

from core import moves, photo
from core.lang import T

TYPES = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP", ".heic": "HEIF", ".heif": "HEIF", ".tif": "TIFF", ".tiff": "TIFF", ".bmp": "BMP", ".gif": "GIF"}
OUT = {"webp": ("WEBP", ".webp"), "png": ("PNG", ".png"), "jpg": ("JPEG", ".jpg")}
EXACT = {"PNG", "BMP", "GIF", "TIFF"}  # από αυτά το WEBP βγαίνει χωρίς καμία απώλεια


def scan(folder):
    return [e for e in moves.files(folder) if os.path.splitext(e.name)[1].lower() in TYPES]


def preview(folder, options):
    fmt, ext = OUT[options["to"]]
    name = ext[1:].upper()
    out_dir, items, skipped, taken = os.path.join(folder, name), [], [], set()
    for e in sorted(scan(folder), key=lambda e: moves.key(e.name)):
        stem, old = os.path.splitext(e.name)
        dst = os.path.join(out_dir, stem + ext)
        try:
            with Image.open(e.path) as im:
                frames, kind = getattr(im, "n_frames", 1), im.format
        except Exception:
            skipped.append({"name": e.name, "why": T("το αρχείο δεν διαβάζεται")})
            continue
        if TYPES[old.lower()] == fmt:
            why = T("είναι ήδη σε αυτή τη μορφή")
        elif frames > 1 and kind in ("GIF", "WEBP", "PNG", "TIFF"):
            why = T("έχει πολλές εικόνες μέσα του")
        elif os.path.exists(dst):
            why = T("υπάρχει ήδη στον νέο φάκελο")
        elif dst.lower() in taken:
            why = T("υπάρχει άλλη εικόνα με το ίδιο όνομα")
        else:
            taken.add(dst.lower())
            items.append({"name": e.name, "src": e.path, "dst": dst, "stamp": moves.stamp(e.path)})
            continue
        skipped.append({"name": e.name, "why": why})
    n = len(items)
    return {"items": items, "skipped": skipped, "out_dir": out_dir, "open": out_dir, "fmt": fmt, "confirm": None,
            "summary": [[T("Θα φτιαχτούν"), T(t"{n} εικόνες {name}") if n != 1 else T(t"1 εικόνα {name}")],
                        [T("Θα γραφτούν"), T(t"Στον φάκελο «{name}»")],
                        [T("Στοιχεία λήψης"), T("Μένουν, μαζί με την τοποθεσία αν υπάρχει")],
                        [T("Οι αρχικές εικόνες"), T("Μένουν όπως είναι")]],
            "warnings": [T("Το JPG δεν έχει διαφάνεια. Όπου υπάρχει, γίνεται λευκό.")] if fmt == "JPEG" and any(i["name"].lower().endswith((".png", ".webp", ".gif")) for i in items) else [],
            "run_label": T(t"Φτιάξε {n} εικόνες {name}") if n != 1 else T(t"Φτιάξε 1 εικόνα {name}")}


def prepare(plan, job):
    os.makedirs(plan["out_dir"], exist_ok=True)


def run(item, plan, job):
    fmt = plan["fmt"]
    with Image.open(item["src"]) as im:
        im.load()
        kind, icc = im.format, im.info.get("icc_profile")
        image = ImageOps.exif_transpose(im)
        exif = image.getexif()
        clear = image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info
        if fmt == "JPEG" and clear:
            image = image.convert("RGBA")
            white = Image.new("RGBA", image.size, "white")
            white.alpha_composite(image)
            image = white.convert("RGB")
        elif image.mode not in ("RGB", "RGBA", "L"):
            icc = None if image.mode == "CMYK" else icc  # το προφίλ του CMYK δεν ταιριάζει σε RGB
            image = image.convert("RGBA" if clear else "RGB")
    extra = {"JPEG": {"quality": 93}, "PNG": {"optimize": True}, "WEBP": {"lossless": True} if kind in EXACT else {"quality": 88, "method": 5}}[fmt]
    if icc:
        extra["icc_profile"] = icc
    if len(exif):
        extra["exif"] = exif.tobytes()
    photo.save_checked(image, item["dst"], fmt, **extra)
    before, after = os.path.getsize(item["src"]), os.path.getsize(item["dst"])
    return T(t"{round(100 * after / max(1, before))}% του αρχικού μεγέθους")
