"""Καθαρά αντίγραφα εγγράφων: φεύγουν ονόματα και κρυφά στοιχεία, το περιεχόμενο μένει ίδιο."""
import os
import re
import uuid
import zipfile

from pypdf import PdfReader, PdfWriter
from pypdf.generic import NameObject

from core import moves, pdf
from core.lang import T, existing

OFFICE = {".docx", ".xlsx", ".pptx"}
FOLDER = "Χωρίς στοιχεία"
PROPS = {"docProps/core.xml": ("dc:creator", "cp:lastModifiedBy", "cp:keywords", "cp:category", "dc:description", "dc:subject", "dc:title", "cp:contentStatus"),
         "docProps/app.xml": ("Company", "Manager", "HyperlinkBase")}


def scan(folder):
    return [e for e in moves.files(folder) if os.path.splitext(e.name)[1].lower() in OFFICE | {".pdf"}]


def _tag(tag):
    return rf"(<{tag}(?:\s[^>]*)?>)([^<]*)(</{tag}>)"


def _clean(name, text):
    """Το ίδιο XML χωρίς ονόματα. Επιστρέφει και όσα ονόματα βρήκε."""
    found = []

    def drop(m, put=""):
        if m[2].strip() and m[2] != put:
            found.append(m[2].strip())
        return m[1] + put + m[3]
    for tag in PROPS.get(name, ()):
        text = re.sub(_tag(tag), drop, text)
    if name == "docProps/custom.xml":
        found += re.findall(r'name="([^"]+)"', text)
        text = re.sub(r"(?s)<property\b.*?</property>", "", text)
    if name.startswith("word/"):  # σχόλια και παρακολούθηση αλλαγών
        text = re.sub(r'(\bw(?:15)?:author=")([^"]*)(")', lambda m: drop(m, "Author"), text)
        text = re.sub(r'(\bw:initials=")([^"]*)(")', lambda m: drop(m, "A"), text)
        if name == "word/people.xml":
            text = re.sub(r"(?s)<w15:person\b.*?</w15:person>", "", text)
    elif name.startswith("xl/"):
        if "comments" in name:
            text = re.sub(_tag("author"), lambda m: drop(m, "Author"), text)
        if name.startswith("xl/persons/"):
            text = re.sub(r'(\bdisplayName=")([^"]*)(")', lambda m: drop(m, "Author"), text)
            text = re.sub(r'(\buserId=")([^"]*)(")', lambda m: drop(m, "Author"), text)
        if name == "xl/workbook.xml":  # το Excel γράφει σε ποιον φάκελο ήταν το αρχείο
            text = re.sub(r'(<x15ac:absPath\b[^>]*\burl=")([^"]*)(")', drop, text)
    elif name in ("ppt/commentAuthors.xml", "ppt/authors.xml"):
        text = re.sub(r'(\bname=")([^"]*)(")', lambda m: drop(m, "Author"), text)
        text = re.sub(r'(\binitials=")([^"]*)(")', lambda m: drop(m, "A"), text)
        text = re.sub(r'(\buserId=")([^"]*)(")', lambda m: drop(m, "Author"), text)
    return text, found


def _office(path):
    """(όνομα, παλιά bytes, νέα bytes) για κάθε κομμάτι, και όσα ονόματα βρέθηκαν."""
    parts, found = [], []
    with zipfile.ZipFile(path) as z:
        if any(n.startswith("_xmlsignatures/") for n in z.namelist()):
            raise ValueError(T("έχει ψηφιακή υπογραφή, που θα χανόταν"))
        for info in z.infolist():
            old = new = z.read(info)
            if info.filename.endswith(".xml") and len(old) < 200_000_000:
                try:
                    text, names = _clean(info.filename, old.decode("utf-8"))
                except UnicodeDecodeError:
                    if info.filename in PROPS:
                        raise ValueError(T("έχει μορφή που δεν αναγνωρίζω"))
                else:
                    new = text.encode("utf-8")
                    found += names
            parts.append((info, old, new))
    return parts, found


def _signed(reader):
    form = reader.trailer["/Root"].get("/AcroForm")
    return bool(form and int(form.get_object().get("/SigFlags", 0)) & 1)


def _pdf(path):
    try:
        reader = pdf.read(path)
        if reader.is_encrypted:
            raise ValueError(T("είναι κλειδωμένο"))
        if _signed(reader):
            raise ValueError(T("έχει ψηφιακή υπογραφή, που θα χανόταν"))
        found = [str(v) for k, v in (reader.metadata or {}).items() if k not in ("/CreationDate", "/ModDate", "/Trapped") and str(v).strip()]
        if "/Metadata" in reader.trailer["/Root"]:
            found = found or ["XMP"]
    except ValueError:
        raise
    except Exception:
        raise ValueError(T("το αρχείο δεν διαβάζεται"))
    return reader, found


def preview(folder, options):
    name = existing(folder, FOLDER)
    out_dir, items, skipped, rows = os.path.join(folder, name), [], [], []
    for e in sorted(scan(folder), key=lambda e: moves.key(e.name)):
        dst = os.path.join(out_dir, e.name)
        try:
            found = (_pdf if e.name.lower().endswith(".pdf") else _office)(e.path)[1]
        except ValueError as error:
            skipped.append({"name": e.name, "why": str(error)})
            continue
        except Exception:  # ένα Word με κωδικό δεν είναι zip
            skipped.append({"name": e.name, "why": T("δεν διαβάζεται, ίσως έχει κωδικό")})
            continue
        if os.path.exists(dst):
            skipped.append({"name": e.name, "why": T("υπάρχει ήδη στον νέο φάκελο")})
            continue
        shown = list(dict.fromkeys(found))
        items.append({"name": e.name, "src": e.path, "dst": dst, "stamp": moves.stamp(e.path)})
        rows.append({"cells": [e.name, ", ".join(s[:60] for s in shown[:6]) + (" …" if len(shown) > 6 else "") or T("τίποτα"), ], "warn": bool(shown)})
    n = len(items)
    return {"items": items, "skipped": skipped, "out_dir": out_dir, "open": out_dir, "confirm": None,
            "summary": [[T("Θα φτιαχτούν"), T(t"{n} καθαρά αντίγραφα") if n != 1 else T("1 καθαρό αντίγραφο")],
                        [T("Τι φεύγει"), T("Όνομα συντάκτη, εταιρεία, τίτλος, λέξεις-κλειδιά και ονόματα στα σχόλια")],
                        [T("Θα γραφτούν"), T(t"Στον φάκελο «{name}»")], [T("Τα αρχικά αρχεία"), T("Μένουν όπως είναι")]],
            "table": {"heads": [T("Αρχείο"), T("Τι έχει γραμμένο μέσα του")], "rows": rows},
            "warnings": [T("Όσα φαίνονται μέσα στο κείμενο, τα ίδια τα σχόλια και οι παλιές εκδόσεις που δείχνει η παρακολούθηση αλλαγών δεν φεύγουν.")] if n else [],
            "run_label": T(t"Φτιάξε {n} καθαρά αντίγραφα") if n != 1 else T("Φτιάξε 1 καθαρό αντίγραφο")}


def prepare(plan, job):
    os.makedirs(plan["out_dir"], exist_ok=True)


def _write_office(src, fp):
    parts, _ = _office(src)
    with zipfile.ZipFile(fp, "w", zipfile.ZIP_DEFLATED) as out:
        for info, old, new in parts:
            copy = zipfile.ZipInfo(info.filename, info.date_time)
            copy.compress_type = info.compress_type if info.compress_type in (0, 8) else 8
            out.writestr(copy, new)


def _check_office(src, tmp):
    parts, found = _office(tmp)
    before = _office(src)[0]
    if found or [(i.filename, new) for i, _, new in before] != [(i.filename, old) for i, old, _ in parts]:
        raise RuntimeError(T("δεν καθαρίστηκαν όλα τα στοιχεία"))


def _write_pdf(src, fp):
    writer = PdfWriter(clone_from=_pdf(src)[0])
    writer.metadata = None
    writer.root_object.pop(NameObject("/Metadata"), None)
    writer.write(fp)


def _check_pdf(src, tmp):
    with open(tmp, "rb") as fp:
        new = PdfReader(fp)
        pages, names = len(new.pages), {k: v for k, v in (new.metadata or {}).items() if k != "/Producer"}
        for page in new.pages:
            page.get_contents()
        left = "/Metadata" in new.trailer["/Root"]
    if names or left or pages != len(PdfReader(src).pages):
        raise RuntimeError(T("δεν καθαρίστηκαν όλα τα στοιχεία"))


def run(item, plan, job):
    write, check = (_write_pdf, _check_pdf) if item["name"].lower().endswith(".pdf") else (_write_office, _check_office)
    tmp = os.path.join(plan["out_dir"], f".nexus-{uuid.uuid4().hex}.part")
    try:
        with open(tmp, "xb") as fp:
            write(item["src"], fp)
            fp.flush()
            os.fsync(fp.fileno())
        check(item["src"], tmp)
        os.rename(tmp, item["dst"])
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return T("καθαρό αντίγραφο")
