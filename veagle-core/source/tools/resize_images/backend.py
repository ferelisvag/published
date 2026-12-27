import os

from PIL import Image, ImageOps

from core import photo
from core.lang import T

FORMATS = {".jpg": "JPEG", ".jpeg": "JPEG", ".png": "PNG", ".webp": "WEBP", ".heic": "JPEG", ".heif": "JPEG"}


def scan(folder):
    return [e for e in os.scandir(folder) if e.is_file() and os.path.splitext(e.name)[1].lower() in FORMATS]


def _target(size, options):
    w, h = size
    if options["mode"] == "percent":
        scale = options["percent"] / 100
    else:
        side = options["px"] if options["mode"] == "px" else int(options["mode"])
        scale = side / max(w, h)
    if scale >= 1:
        return None
    return max(1, round(w * scale)), max(1, round(h * scale))


def preview(folder, options):
    label = f"{options['percent']}%" if options["mode"] == "percent" else (
        str(options["px"]) if options["mode"] == "px" else options["mode"])
    name = T(t"Μικρές {label}")
    out_dir = os.path.join(folder, name)
    items, skipped, taken = [], [], set()
    for e in sorted(scan(folder), key=lambda e: e.name.lower()):
        stem, ext = os.path.splitext(e.name)
        dst = os.path.join(out_dir, stem + ".jpg" if ext.lower() in photo.HEIC else e.name)
        try:
            with Image.open(e.path) as im:
                small, frames = _target(im.size, options), getattr(im, "n_frames", 1)
        except Exception:
            skipped.append({"name": e.name, "why": T("το αρχείο δεν διαβάζεται")})
            continue
        if os.path.exists(dst):
            why = T("υπάρχει ήδη στον νέο φάκελο")
        elif dst.lower() in taken:
            why = T("υπάρχει άλλη εικόνα με το ίδιο όνομα")
        elif frames > 1 and FORMATS[ext.lower()] != "JPEG":
            why = T("είναι κινούμενη εικόνα")
        elif not small:
            why = T("είναι ήδη μικρή")
        else:
            taken.add(dst.lower())
            st = os.stat(e.path)
            items.append({"name": e.name, "src": e.path, "dst": dst, "stamp": (st.st_size, st.st_mtime_ns)})
            continue
        skipped.append({"name": e.name, "why": why})
    n = len(items)
    size = T(t"Στο {label} του αρχικού") if options["mode"] == "percent" else T(t"Η μεγάλη πλευρά γίνεται {label} pixel")
    return {"items": items, "skipped": skipped, "out_dir": out_dir, "options": options, "open": out_dir,
            "summary": [[T("Θα φτιαχτούν"), T(t"{n} μικρότερες εικόνες") if n != 1 else T("1 μικρότερη εικόνα")],
                        [T("Μέγεθος"), size],
                        [T("Θα γραφτούν"), T(t"Στον φάκελο «{name}», μέσα στο «{os.path.basename(folder) or folder}»")],
                        [T("Στοιχεία λήψης"), T("Μένουν και στα μικρά αρχεία, μαζί με την τοποθεσία αν υπάρχει")],
                        [T("Οι αρχικές εικόνες"), T("Μένουν όπως είναι")]],
            "run_label": T(t"Φτιάξε {n} μικρότερες εικόνες") if n != 1 else T("Φτιάξε 1 μικρότερη εικόνα"),
            "warnings": [], "confirm": None}


def prepare(plan, job):
    os.makedirs(plan["out_dir"], exist_ok=True)


def run(item, plan, job):
    if os.path.exists(item["dst"]):
        raise FileExistsError(item["dst"])
    fmt = FORMATS[os.path.splitext(item["name"])[1].lower()]
    with Image.open(item["src"]) as im:
        im.load()
        icc = im.info.get("icc_profile")
        image = ImageOps.exif_transpose(im)
        exif = image.getexif()
        size = _target(image.size, plan["options"])
        if image.mode == "P":
            image = image.convert("RGBA" if "transparency" in image.info else "RGB")
        if fmt == "JPEG" and image.mode not in ("RGB", "L", "CMYK"):
            image = image.convert("RGB")
        image = image.resize(size, Image.Resampling.LANCZOS)
    extra = {"quality": 90} if fmt in ("JPEG", "WEBP") else {"optimize": True}
    if icc:
        extra["icc_profile"] = icc
    if len(exif):
        extra["exif"] = exif.tobytes()
    photo.save_checked(image, item["dst"], fmt, **extra)
    return f"{size[0]}×{size[1]}"
