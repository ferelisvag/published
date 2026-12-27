import io
import os

from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter, Transformation

from core import moves, pdf, photo
from core.lang import T

TYPES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"} | photo.HEIC
A4, MARGIN = (595.28, 841.89), 20
SIDE = {"normal": 2000, "best": 3500}


def scan(folder):
    return [e for e in moves.files(folder) if os.path.splitext(e.name)[1].lower() in TYPES]


def preview(folder, options):
    files = pdf.chosen(scan(folder), options["files"])
    if not files:
        raise ValueError(T("Διάλεξε τουλάχιστον μία εικόνα"))
    for e in files:
        try:
            with Image.open(e.path) as im:
                im.size
        except Exception:
            raise ValueError(T(t"Το «{e.name}» δεν διαβάζεται. Ξετσέκαρέ το για να συνεχίσεις."))
    n = len(files)
    return pdf.one_result([e.path for e in files], pdf.free_name(folder, T("Φωτογραφίες")),
                          [[T("Σελίδες"), T(t"{n}, μία για κάθε εικόνα, σε μέγεθος A4")]],
                          T(t"Φτιάξε PDF με {n} σελίδες") if n != 1 else T("Φτιάξε PDF με 1 σελίδα"), side=SIDE[options["quality"]],
                          table={"heads": [T("Σελίδα"), T("Εικόνα")], "rows": [{"cells": [str(i), e.name], "warn": False} for i, e in enumerate(files, 1)]})


def _page(path, side):
    with Image.open(path) as im:
        image = ImageOps.exif_transpose(im)
        if image.mode in ("RGBA", "LA", "PA") or "transparency" in image.info:
            image = image.convert("RGBA")
            white = Image.new("RGBA", image.size, "white")
            white.alpha_composite(image)
            image = white
        image = image.convert("RGB")
    image.thumbnail((side, side), Image.Resampling.LANCZOS)
    out = io.BytesIO()
    image.save(out, "PDF", resolution=72, quality=88)
    return PdfReader(out).pages[0], image.size


def run(item, plan, job):
    writer = PdfWriter()
    paths = [item["src"], *(p for p, _ in item["more"])]
    for i, path in enumerate(paths, 1):
        job.step(T(t"Σελίδα {i} από {len(paths)}"))
        page, (w, h) = _page(path, plan["side"])
        width, height = A4 if h >= w else A4[::-1]
        scale = min((width - 2 * MARGIN) / w, (height - 2 * MARGIN) / h)
        sheet = writer.add_blank_page(width, height)
        sheet.merge_transformed_page(page, Transformation().scale(scale).translate((width - w * scale) / 2, (height - h * scale) / 2))
    job.step(T("Γράφω το PDF"))
    pdf.save_checked(writer, item["dst"], len(paths))
    return T(t"{len(paths)} σελίδες")
