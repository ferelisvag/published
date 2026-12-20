from pypdf import PdfWriter

from core import pdf
from core.lang import T

scan = pdf.scan


def preview(folder, options):
    files = pdf.chosen(scan(folder), options["files"])
    if len(files) < 2:
        raise ValueError(T("Διάλεξε τουλάχιστον δύο PDF"))
    counts = [len(pdf.read(e.path).pages) for e in files]
    dst = pdf.free_name(folder, T("Ενωμένο"))
    return pdf.one_result([e.path for e in files], dst,
                          [[T("Θα ενωθούν"), T(t"{len(files)} PDF, συνολικά {sum(counts)} σελίδες")]],
                          T(t"Ένωσε {len(files)} PDF"), pages=sum(counts),
                          table={"heads": [T("Σειρά"), T("Αρχείο"), T("Σελίδες")],
                                 "rows": [{"cells": [str(i), e.name, str(n)], "warn": False} for i, (e, n) in enumerate(zip(files, counts), 1)]})


def run(item, plan, job):
    writer = PdfWriter()
    paths = [item["src"], *(p for p, _ in item["more"])]
    for i, path in enumerate(paths, 1):
        job.step(T(t"Αρχείο {i} από {len(paths)}"))
        writer.append(pdf.read(path))
    job.step(T("Γράφω το νέο PDF"))
    pdf.save_checked(writer, item["dst"], plan["pages"])
    return T(t"{plan['pages']} σελίδες")
