import os

from PIL import Image, ImageFilter, ImageOps

from core import moves, photo
from core.lang import T

TYPES = {".jpg", ".jpeg", ".png", ".webp"} | photo.HEIC
SIZES = {"square": (1080, 1080), "portrait": (1080, 1350), "story": (1080, 1920), "wide": (1200, 630), "cover": (1640, 624), "viber": (1600, 1600)}
NAMES = {"square": "Τετράγωνες", "portrait": "Όρθιες", "story": "Story", "wide": "Για link", "cover": "Εξώφυλλο", "viber": "Viber"}


def scan(folder):
    return [e for e in moves.files(folder) if os.path.splitext(e.name)[1].lower() in TYPES]


def preview(folder, options):
    w, h = SIZES[options["size"]]
    name = f"{T(NAMES[options['size']])} {w}x{h}"
    out_dir, items, skipped, taken, rows, small = os.path.join(folder, name), [], [], set(), [], 0
    for e in sorted(scan(folder), key=lambda e: moves.key(e.name)):
        dst = os.path.join(out_dir, os.path.splitext(e.name)[0] + ".jpg")
        try:
            with Image.open(e.path) as im:
                size = im.size if im.getexif().get(photo.ORIENTATION, 1) < 5 else im.size[::-1]
        except Exception:
            skipped.append({"name": e.name, "why": T("το αρχείο δεν διαβάζεται")})
            continue
        if os.path.exists(dst) or dst.lower() in taken:
            skipped.append({"name": e.name, "why": T("υπάρχει ήδη στον νέο φάκελο")})
            continue
        taken.add(dst.lower())
        low = options["size"] != "viber" and max(w / size[0], h / size[1]) > 1.2 and options["fit"] == "crop"
        small += low
        items.append({"name": e.name, "src": e.path, "dst": dst, "stamp": moves.stamp(e.path)})
        rows.append({"cells": [e.name, f"{size[0]}×{size[1]}", T("μικρή, θα βγει θολή") if low else T("εντάξει")], "warn": low})
    n = len(items)
    how = T("Χωράνε ολόκληρες, χωρίς γέμισμα") if options["size"] == "viber" else T("Κόβεται ό,τι περισσεύει γύρω γύρω") if options["fit"] == "crop" else T("Φαίνονται ολόκληρες, με θολό φόντο γύρω τους")
    return {"items": items, "skipped": skipped, "out_dir": out_dir, "open": out_dir, "size": (w, h), "mode": "inside" if options["size"] == "viber" else options["fit"], "confirm": None,
            "summary": [[T("Θα φτιαχτούν"), T(t"{n} εικόνες, {w}×{h} pixel") if n != 1 else T(t"1 εικόνα, {w}×{h} pixel")], [T("Πώς ταιριάζουν"), how],
                        [T("Θα γραφτούν"), T(t"Στον φάκελο «{name}»")], [T("Τοποθεσία και στοιχεία λήψης"), T("Δεν γράφονται στις νέες")],
                        [T("Οι αρχικές εικόνες"), T("Μένουν όπως είναι")]],
            "table": {"heads": [T("Αρχείο"), T("Μέγεθος τώρα"), T("Σημείωση")], "rows": rows},
            "warnings": [T(t"{small} εικόνες είναι μικρότερες από όσο χρειάζεται και θα βγουν λίγο θολές.")] if small else [],
            "run_label": T(t"Φτιάξε {n} εικόνες") if n != 1 else T("Φτιάξε 1 εικόνα")}


def prepare(plan, job):
    os.makedirs(plan["out_dir"], exist_ok=True)


def run(item, plan, job):
    size = plan["size"]
    with Image.open(item["src"]) as im:
        im.load()
        icc = im.info.get("icc_profile") if im.mode in ("RGB", "RGBA") else None
        image = ImageOps.exif_transpose(im)
        if image.mode != "RGB":
            image = image.convert("RGBA")
            white = Image.new("RGBA", image.size, "white")
            white.alpha_composite(image)
            image = white.convert("RGB")
    if plan["mode"] == "inside":
        image.thumbnail(size, Image.Resampling.LANCZOS)
    elif plan["mode"] == "crop":
        image = ImageOps.fit(image, size, Image.Resampling.LANCZOS)
    else:
        back = ImageOps.fit(image, (size[0] // 4, size[1] // 4)).filter(ImageFilter.GaussianBlur(12)).resize(size, Image.Resampling.BICUBIC)
        front = ImageOps.contain(image, size, Image.Resampling.LANCZOS)
        back.paste(front, ((size[0] - front.width) // 2, (size[1] - front.height) // 2))
        image = back
    photo.save_checked(image, item["dst"], "JPEG", quality=92, **({"icc_profile": icc} if icc else {}))
    return f"{image.width}×{image.height}"
