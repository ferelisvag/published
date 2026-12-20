import os
import re

from pypdf import PdfWriter

from core import moves, pdf
from core.lang import T

scan = pdf.scan


def parse_pages(text, total):
    """«1-3, 5» -> [0, 1, 2, 4]. Κρατά τη σειρά που έγραψε ο χρήστης."""
    out = []
    for part in re.split(r"[,;\s]+", re.sub(r"\s*[-–]\s*", "-", text.strip())):
        match = re.fullmatch(r"(\d{1,6})(?:-(\d{1,6}))?", part)
        if not match:
            raise ValueError(T("Γράψε τις σελίδες με αριθμούς, για παράδειγμα 1-3, 5"))
        first, last = int(match[1]), int(match[2] or match[1])
        if not 1 <= first <= last <= total:
            raise ValueError(T(t"Το PDF έχει {total} σελίδες. Έλεγξε το «{part}»."))
        out += [p for p in range(first - 1, last) if p not in out]
    return out


def preview(folder, options):
    files = pdf.chosen(scan(folder), options["files"])
    if len(files) != 1:
        raise ValueError(T("Διάλεξε ένα PDF"))
    source = files[0]
    total = len(pdf.read(source.path).pages)
    stem = os.path.splitext(source.name)[0]
    if options["mode"] == "range":
        pages = parse_pages(options["pages"], total)
        return pdf.one_result([source.path], pdf.free_name(folder, T(t"{stem} σελίδες")),
                              [[T("Από το"), T(t"{source.name}, που έχει {total} σελίδες")],
                               [T("Θα κρατηθούν"), T("Σελίδες ") + ", ".join(str(p + 1) for p in pages[:30]) + (" …" if len(pages) > 30 else "")]],
                              T(t"Φτιάξε PDF με {len(pages)} σελίδες") if len(pages) != 1 else T("Φτιάξε PDF με 1 σελίδα"), pages=pages)
    if total > 2000:
        raise ValueError(T("Το PDF έχει πάνω από 2000 σελίδες. Διάλεξε «Μόνο μερικές σελίδες»."))
    out_dir, width = os.path.join(folder, T(t"{stem} ανά σελίδα")), max(2, len(str(total)))
    items, skipped = [], []
    for i in range(total):
        name = f"{stem} {i + 1:0{width}d}.pdf"
        dst = os.path.join(out_dir, name)
        if os.path.exists(dst):
            skipped.append({"name": name, "why": T("υπάρχει ήδη")})
        else:
            items.append({"name": name, "src": source.path, "dst": dst, "stamp": moves.stamp(source.path), "pages": [i]})
    n = len(items)
    return {"items": items, "skipped": skipped, "open": out_dir, "out_dir": out_dir, "warnings": [], "confirm": None,
            "summary": [[T("Από το"), T(t"{source.name}, που έχει {total} σελίδες")], [T("Θα φτιαχτούν"), T(t"{n} PDF, ένα για κάθε σελίδα")],
                        [T("Θα γραφτούν"), T(t"Στον φάκελο «{os.path.basename(out_dir)}»")], [T("Το αρχικό PDF"), T("Μένει όπως είναι")]],
            "run_label": T(t"Φτιάξε {n} PDF")}


def prepare(plan, job):
    if plan.get("out_dir"):
        os.makedirs(plan["out_dir"], exist_ok=True)
    plan["reader"] = pdf.read(plan["items"][0]["src"])


def run(item, plan, job):
    pages = item.get("pages") or plan["pages"]
    writer = PdfWriter()
    for i in pages:
        writer.add_page(plan["reader"].pages[i])
    pdf.save_checked(writer, item["dst"], len(pages))
    return T(t"{len(pages)} σελίδες")
