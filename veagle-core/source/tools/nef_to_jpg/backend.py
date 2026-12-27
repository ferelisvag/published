import os

import rawpy
from PIL import Image

from core import photo, recycle
from core.lang import T


def scan(folder):
    return [e for e in os.scandir(folder) if e.is_file() and not e.name.startswith(".") and os.path.splitext(e.name)[1].lower() in photo.RAW | photo.HEIC]


def preview(folder, options):
    out_dir = os.path.join(folder, "JPG") if options["dest"] == "sub" else folder
    items, skipped, taken = [], [], set()
    for e in sorted(scan(folder), key=lambda e: e.name.lower()):
        dst = os.path.join(out_dir, os.path.splitext(e.name)[0] + ".jpg")
        if os.path.exists(dst):
            skipped.append({"name": e.name, "why": T("υπάρχει ήδη JPG με αυτό το όνομα")})
            continue
        if dst.lower() in taken:
            skipped.append({"name": e.name, "why": T("υπάρχει άλλη φωτογραφία με το ίδιο όνομα, που θα γίνει αυτό το JPG")})
            continue
        taken.add(dst.lower())
        st = os.stat(e.path)
        items.append({"name": e.name, "src": e.path, "dst": dst, "stamp": (st.st_size, st.st_mtime_ns)})
    to_bin = options["originals"] == "bin"
    blocked = recycle.problem(folder, sum(i["stamp"][0] for i in items)) if to_bin and items else None
    where = os.path.basename(folder) or folder
    n = len(items)
    plan = {
        "items": items, "skipped": skipped, "out_dir": out_dir, "bin": to_bin and not blocked,
        "quality": int(options["quality"]), "open": out_dir, "next": "rename_by_date",
        "summary": [
            [T("Θα μετατραπούν"), T(t"{n} φωτογραφίες") if n != 1 else T("1 φωτογραφία")],
            [T("Θα γραφτούν"), T(t"Στον φάκελο «JPG», μέσα στο «{where}»") if out_dir != folder else T(t"Στον ίδιο φάκελο, «{where}»")],
            [T("Στοιχεία λήψης"), T("Ημερομηνία, ISO, φακός και τοποθεσία (αν υπάρχει) περνούν στο JPG")],
            [T("Αν υπάρχει ήδη JPG"), T("Δεν το αντικαθιστώ, το προσπερνώ")],
            [T("Οι αρχικές"), T("Θα πάνε στον Κάδο, ένα ένα, αφού ελεγχθεί το JPG τους") if to_bin and not blocked
             else T("Μένουν στη θέση τους")]],
        "run_label": T(t"Μετατροπή {n} φωτογραφιών") if n != 1 else T("Μετατροπή 1 φωτογραφίας"),
        "warnings": [T(t"{blocked} Γι' αυτό οι αρχικές φωτογραφίες θα μείνουν στη θέση τους.")] if blocked else [],
        "confirm": None}
    if plan["bin"]:
        plan["confirm"] = {"title": T(t"Ναι, θέλω {T('οι ') + str(n) + T(' αρχικές φωτογραφίες να πάνε') if n != 1 else T('η αρχική φωτογραφία να πάει')} στον Κάδο."),
                           "text": T("Μπορείς να τα επαναφέρεις μέχρι να αδειάσεις τον Κάδο.")}
    return plan


def prepare(plan, job):
    os.makedirs(plan["out_dir"], exist_ok=True)


def run(item, plan, job):
    if os.path.exists(item["dst"]):
        raise FileExistsError(item["dst"])
    extra, dated, message = {}, False, T("έγινε JPG")
    heic = os.path.splitext(item["name"])[1].lower() in photo.HEIC
    if heic:
        with Image.open(item["src"]) as im:
            image = im.convert("RGB")
            if im.info.get("icc_profile"):  # τα χρώματα του iPhone
                extra["icc_profile"] = im.info["icc_profile"]
    else:
        with rawpy.imread(item["src"]) as raw:
            image = Image.fromarray(raw.postprocess(use_camera_wb=True, output_bps=8))
    try:
        if heic:
            with Image.open(item["src"]) as im:
                exif = photo.exif_from_image(im)
        else:
            exif = photo.exif_from_raw(item["src"])
        extra["exif"], dated = exif.tobytes(), 0x9003 in exif.get_ifd(photo.EXIF_IFD)
    except Exception:
        pass
    if not dated:
        message = T("έγινε JPG, χωρίς ημερομηνία λήψης")
        job.note(T("Σε μερικές φωτογραφίες δεν βρήκα ημερομηνία λήψης. Οι αρχικές τους δεν πήγαν στον Κάδο.")
                 if plan["bin"] else T("Σε μερικές φωτογραφίες δεν βρήκα ημερομηνία λήψης."))
    photo.save_checked(image, item["dst"], "JPEG", quality=plan["quality"], subsampling=0 if plan["quality"] > 90 else 2, **extra)
    if plan["bin"] and dated:
        # Μόνο εδώ, αφού το JPG γράφτηκε και διαβάστηκε ολόκληρο.
        try:
            if recycle.recycle(item["src"]):
                message += T(", το αρχικό πήγε στον Κάδο")
            else:
                plan["bin"] = False
                message += T(", το αρχικό αφαιρέθηκε αλλά δεν το βρήκα στον Κάδο")
                job.note(T(t"Δεν μπόρεσα να επιβεβαιώσω ότι το {item['name']} μπήκε στον Κάδο. Σταμάτησα να μετακινώ τις υπόλοιπες."))
        except Exception:
            plan["bin"] = False
            job.note(T(t"Το {item['name']} δεν μπόρεσε να πάει στον Κάδο. Οι υπόλοιπες αρχικές μένουν στη θέση τους."))
    return message
