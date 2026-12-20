import os

from PIL import Image, ImageDraw, ImageOps

from core import moves, pdf, photo
from core.lang import T

TYPES = {".jpg", ".jpeg", ".png", ".webp"} | photo.HEIC
PAPER = {"10x15": (150, 100), "a4": (210, 297)}
UP = {"top": 0.0, "upper": 0.25, "middle": 0.5}


def mm(value):
    return round(value * 300 / 25.4)


def scan(folder):
    return [e for e in moves.files(folder) if os.path.splitext(e.name)[1].lower() in TYPES]


def _grid(paper, size):
    (pw, ph), (w, h), gap, edge = PAPER[paper], size, 2, 3
    return (pw - 2 * edge + gap) // (w + gap), (ph - 2 * edge + gap) // (h + gap)


def preview(folder, options):
    files = pdf.chosen(scan(folder), options["files"])
    if len(files) != 1:
        raise ValueError(T("Διάλεξε μία φωτογραφία"))
    size = (options["w"], options["h"]) if options["size"] == "own" else tuple(int(x) for x in options["size"].split("x"))
    columns, rows = _grid(options["paper"], size)
    if columns < 1 or rows < 1:
        raise ValueError(T("Αυτό το μέγεθος δεν χωράει στο χαρτί. Διάλεξε A4."))
    with Image.open(files[0].path) as im:
        shape = im.size if im.getexif().get(photo.ORIENTATION, 1) < 5 else im.size[::-1]
    scale = min(shape[0] / mm(size[0]), shape[1] / mm(size[1]))
    stem, n = os.path.join(folder, f"{os.path.splitext(files[0].name)[0]} {size[0]}x{size[1]}mm"), 1
    while os.path.exists(dst := stem + ("" if n == 1 else f" {n}") + ".jpg"):
        n += 1
    plan = pdf.one_result([files[0].path], dst, [
        [T("Κάθε φωτογραφία"), T(t"{size[0]}×{size[1]} χιλιοστά")], [T("Στο χαρτί"), T(t"{columns * rows} ίδιες φωτογραφίες, με γραμμές για κόψιμο")],
        [T("Εκτύπωση"), T("Σε πραγματικό μέγεθος (100%), όχι «προσαρμογή στη σελίδα»")]], T("Φτιάξε το φύλλο"),
        size=size, grid=(columns, rows), paper=options["paper"], up=UP[options["up"]])
    if scale < 0.9:
        plan["warnings"].append(T("Η φωτογραφία είναι μικρή και θα τυπωθεί λίγο θολή. Αν έχεις μεγαλύτερη, χρησιμοποίησε εκείνη."))
    return plan


def run(item, plan, job):
    with Image.open(item["src"]) as im:
        image = ImageOps.exif_transpose(im).convert("RGB")
    size, (columns, rows), paper = tuple(mm(x) for x in plan["size"]), plan["grid"], tuple(mm(x) for x in PAPER[plan["paper"]])
    one = ImageOps.fit(image, size, Image.Resampling.LANCZOS, centering=(0.5, plan["up"]))
    sheet, gap = Image.new("RGB", paper, "white"), mm(2)
    draw = ImageDraw.Draw(sheet)
    left, top = (paper[0] - columns * size[0] - (columns - 1) * gap) // 2, (paper[1] - rows * size[1] - (rows - 1) * gap) // 2
    for r in range(rows):
        for c in range(columns):
            x, y = left + c * (size[0] + gap), top + r * (size[1] + gap)
            sheet.paste(one, (x, y))
            draw.rectangle((x - 1, y - 1, x + size[0], y + size[1]), outline="#b0b0b0")
    photo.save_checked(sheet, item["dst"], "JPEG", quality=95, dpi=(300, 300))
    return T(t"{columns * rows} φωτογραφίες στο φύλλο")
