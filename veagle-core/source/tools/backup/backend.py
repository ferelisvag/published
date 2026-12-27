"""Έχει δική του σελίδα (#backup). Η λογική είναι στο core/backup.py."""
from core import backup
from core.lang import T

prepare, run, finish = backup.prepare, backup.run, backup.finish


def scan(folder):
    raise ValueError(T("Άνοιξε το αντίγραφο ασφαλείας από την αρχική"))


def preview(folder, options):
    scan(folder)
