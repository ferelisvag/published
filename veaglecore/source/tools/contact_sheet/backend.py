import io
import os

from PIL import Image, ImageDraw, ImageFont, ImageOps
from pypdf import PdfReader, PdfWriter

from core import moves, pdf, photo
from core.lang import T

TYPES = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp"} | photo.HEIC
W, H, MARGIN, GAP = 1654, 2339, 80, 24  # A4 στα 200 dpi


def scan(folder):
    return [e for e in moves.files(folder) if os.path.splitext(e.name)[1].lower() in TYPES]


def _layout(columns, names):
    cell = (W - 2 * MARGIN - (columns - 1) * GAP) // columns
    high = cell * 3 // 4 + (34 if names else 0)
    return cell, high, (H - 2 * MARGIN - 40 + GAP) // (high + GAP)


def preview(folder, options):
    files = sorted(scan(folder), key=lambda e: moves.key(e.name))
    if not files:
        raise ValueError(T("Δεν υπάρχουν εικόνες σε αυτόν τον φάκελο"))
    if len(files) > 3000:
        raise ValueError(T("Ο φάκελος έχει πάνω από 3000 εικόνες. Χώρισέ τις σε μικρότερους φακέλους."))
    columns, names, n = int(options["columns"]), options["names"] == "yes", len(files)
    per = columns * _layout(columns, names)[2]
    pages = -(-n // per)
    return pdf.one_result([e.path for e in files], pdf.free_name(folder, T("Μικρογραφίες")),
                          [[T("Εικόνες"), str(n)], [T("Σελίδες"), T(t"{pages}, με έως {per} εικόνες η καθεμία, σε μέγεθος A4")]],
                          T("Φτιάξε τη σελίδα με τις μικρογραφίες"), columns=columns, names=names, per=per, pages=pages)


def _font(size):
    try:
        return ImageFont.truetype(os.path.join(os.environ.get("SystemRoot", "C:\\Windows"), "Fonts", "segoeui.ttf"), size)
    except OSError:
        return ImageFont.load_default(size)


def _fit(draw, text, font, width):
    if draw.textlength(text, font) <= width:
        return text
    while len(text) > 4 and draw.textlength(text + "…", font) > width:
        text = text[:-1]
    return text + "…"


def run(item, plan, job):
    paths = [item["src"], *(p for p, _ in item["more"])]
    cell, high, _ = _layout(plan["columns"], plan["names"])
    photo_high, writer, bad, font = cell * 3 // 4, PdfWriter(), [], _font(22)
    for page in range(plan["pages"]):
        sheet = Image.new("RGB", (W, H), "white")
        draw = ImageDraw.Draw(sheet)
        for i, path in enumerate(paths[page * plan["per"]:(page + 1) * plan["per"]]):
            job.step(T(t"Εικόνα {page * plan['per'] + i + 1} από {len(paths)}"))
            x, y = MARGIN + i % plan["columns"] * (cell + GAP), MARGIN + i // plan["columns"] * (high + GAP)
            try:
                with Image.open(path) as im:
                    im.draft("RGB", (cell * 2, cell * 2))  # διαβάζει μικρή έκδοση από JPG, πολύ πιο γρήγορα
                    small = ImageOps.exif_transpose(im)
                    small.thumbnail((cell, photo_high), Image.Resampling.LANCZOS)
                    small = small.convert("RGBA")
                at = (x + (cell - small.width) // 2, y + (photo_high - small.height) // 2)
                sheet.paste(small, at, small)
            except Exception:
                bad.append(os.path.basename(path))
                draw.rectangle((x, y, x + cell, y + photo_high), outline="#999999", width=2)
            if plan["names"]:
                name = _fit(draw, os.path.basename(path), font, cell)
                draw.text((x + cell / 2, y + photo_high + 4), name, "#222222", font, "ma")
        draw.text((W / 2, H - MARGIN / 2), f"{os.path.basename(os.path.dirname(paths[0]))}  ·  {page + 1} / {plan['pages']}", "#666666", font, "mm")
        out = io.BytesIO()
        sheet.save(out, "PDF", resolution=200, quality=85)
        writer.add_page(PdfReader(out).pages[0])
    job.step(T("Γράφω το PDF"))
    pdf.save_checked(writer, item["dst"], plan["pages"])
    if bad:
        job.note(T(t"{len(bad)} εικόνες δεν διαβάστηκαν και έχουν άδειο πλαίσιο: {', '.join(bad[:10])}"))
    return T(t"{plan['pages']} σελίδες") if plan["pages"] != 1 else T("1 σελίδα")
