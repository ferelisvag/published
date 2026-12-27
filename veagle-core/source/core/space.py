"""Τι πιάνει χώρο: μετράει φακέλους και τους δείχνει σαν δέντρο. Μόνο διαβάζει, δεν αλλάζει και δεν σβήνει τίποτα.

Μετράει τον χώρο που πιάνει κάθε αρχείο στον δίσκο, όχι το μέγεθος που δηλώνει: αρχεία μόνο στο cloud μετράνε σχεδόν μηδέν.
"""
import ctypes
import heapq
import os
import shutil
import struct
import subprocess
import threading
from array import array
from ctypes import wintypes

import psutil

from .backup import BAD_HANDLE, CLOUD_ONLY, k32, lp
from .lang import T

PAGE, BIG = 100, 50
DIRECTORY, REPARSE = 0x10, 0x400
LINKS = (0xA0000003, 0xA000000C)  # junction, symlink: δείχνουν αλλού, θα μετρούσαν δύο φορές
ENTRY = struct.Struct("<II4qqqIII")  # η αρχή του FILE_ID_BOTH_DIR_INFO
k32.GetFileInformationByHandleEx.argtypes = [wintypes.HANDLE, ctypes.c_int, ctypes.c_void_p, wintypes.DWORD]


def drives():
    out = []
    for part in psutil.disk_partitions():
        try:
            use = shutil.disk_usage(part.mountpoint)
        except OSError:  # π.χ. άδειος αναγνώστης καρτών
            continue
        out.append({"path": part.mountpoint, "free": use.free, "total": use.total})
    return out


def _slow(folder):
    """Για δίσκους δικτύου και συστήματα που δεν λένε πόσο πιάνει κάθε αρχείο."""
    with os.scandir(lp(folder)) as entries:
        for e in entries:
            try:
                st = e.stat(follow_symlinks=False)
            except OSError:
                continue
            if e.is_symlink() or e.is_junction():
                continue
            yield e.name, st.st_file_attributes, 0 if st.st_file_attributes & CLOUD_ONLY else st.st_size, int(st.st_mtime), 0


def entries(folder, buffer=None):
    """(όνομα, ιδιότητες, χώρος στον δίσκο, τελευταία αλλαγή, αριθμός αρχείου) για ό,τι έχει ο φάκελος."""
    handle = k32.CreateFileW(lp(folder), 1, 7, None, 3, 0x02000000, None)
    if handle in (None, BAD_HANDLE):
        raise ctypes.WinError(ctypes.get_last_error())
    buffer = buffer or ctypes.create_string_buffer(1 << 18)
    try:
        first = True
        while k32.GetFileInformationByHandleEx(handle, 10, buffer, len(buffer)):
            first, at, raw = False, 0, memoryview(buffer)
            while True:
                step, _, _, _, wrote, _, _, space, attributes, length, tag = ENTRY.unpack_from(raw, at)
                name = bytes(raw[at + 104:at + 104 + length]).decode("utf-16-le", "surrogatepass")
                if name not in (".", "..") and not (attributes & REPARSE and tag in LINKS):
                    yield name, attributes, space, (wrote - 116444736000000000) // 10000000, int.from_bytes(raw[at + 96:at + 104], "little")
                if not step:
                    break
                at += step
        error = ctypes.get_last_error()
    finally:
        k32.CloseHandle(handle)
    if error != 18:  # ERROR_NO_MORE_FILES
        if not first or error == 5:
            raise ctypes.WinError(error)
        yield from _slow(folder)


class Scan:
    def __init__(self, root):
        self.root = os.path.abspath(root)
        self.files = self.bytes = self.denied = self.cloud = 0
        self.finished, self.cancelled, self.error, self.current = False, False, None, ""
        self._stop = threading.Event()
        # Κάθε φάκελος είναι ένας αριθμός: όνομα, φάκελος που τον περιέχει, μέγεθος. Έτσι ένας δίσκος με 300.000 φακέλους δεν γεμίζει τη μνήμη.
        self.names, self.parent = [self.root], array("l", [-1])
        self.total, self.count, self.latest = (array("q", [0]) for _ in range(3))
        self.big = []  # τα πιο μεγάλα αρχεία: (χώρος, φάκελος, όνομα)
        self.drive = None

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def cancel(self):
        self._stop.set()

    def _run(self):
        try:
            self._walk()
            if os.path.splitdrive(self.root)[1] == "\\":
                use = shutil.disk_usage(self.root)
                self.drive = {"total": use.total, "free": use.free, "unknown": max(0, use.used - self.total[0])}
        except Exception as error:
            self.error = T("Ο φάκελος δεν διαβάζεται") if isinstance(error, OSError) else T("Κάτι πήγε στραβά στη μέτρηση")
        finally:
            self.cancelled = self._stop.is_set()
            self.finished = True

    def _walk(self):
        todo, seen, buffer = [(0, self.root)], set(), ctypes.create_string_buffer(1 << 18)
        windows = os.path.normcase(os.environ.get("SystemRoot", "C:\\Windows"))
        while todo:
            if self._stop.is_set():
                return
            index, folder = todo.pop()
            self.current = folder
            total = count = latest = 0
            system = os.path.normcase(folder).startswith(windows)
            try:
                for name, attributes, space, when, number in entries(folder, buffer):
                    if attributes & DIRECTORY:
                        self.names.append(name)
                        self.parent.append(index)
                        for numbers in (self.total, self.count, self.latest):
                            numbers.append(0)
                        todo.append((len(self.names) - 1, os.path.join(folder, name)))
                        continue
                    count += 1
                    latest = max(latest, when)
                    if attributes & CLOUD_ONLY:
                        self.cloud += 1
                    if system and number:  # τα Windows έχουν το ίδιο αρχείο με πολλά ονόματα: ο χώρος μετρά μία φορά
                        if number in seen:
                            continue
                        seen.add(number)
                    total += space
                    if len(self.big) < BIG:
                        heapq.heappush(self.big, (space, index, name))
                    elif space > self.big[0][0]:
                        heapq.heapreplace(self.big, (space, index, name))
            except OSError:
                if folder == self.root:
                    raise
                self.denied += 1
            self.total[index], self.count[index], self.latest[index] = total, count, latest
            self.files += count
            self.bytes += total
        for i in range(len(self.names) - 1, 0, -1):  # κάθε φάκελος έχει μεγαλύτερο αριθμό από αυτόν που τον περιέχει
            up = self.parent[i]
            self.total[up] += self.total[i]
            self.count[up] += self.count[i]
            self.latest[up] = max(self.latest[up], self.latest[i])

    def _path(self, index):
        names = []
        while index >= 0:
            names.append(self.names[index])
            index = self.parent[index]
        return os.path.join(*reversed(names))

    def _find(self, folder):
        """Ο αριθμός ενός φακέλου της μέτρησης, ή None."""
        root = self.root.rstrip("\\")
        if not isinstance(folder, str) or folder != self.root and not folder.startswith(root + "\\"):
            return None
        index = 0
        for name in folder[len(root):].strip("\\").split("\\") if folder != self.root else []:
            index = next((i for i in self._inside(index) if self.names[i] == name), None)
            if index is None:
                return None
        return index

    def _inside(self, index):
        return [i for i, up in enumerate(self.parent) if up == index]

    def progress(self):
        return {"root": self.root, "files": self.files, "bytes": self.bytes, "current": self.current, "finished": self.finished,
                "cancelled": self.cancelled, "error": self.error}

    def _ready(self):
        if not self.finished or self.cancelled or self.error:
            raise ValueError(T("Η μέτρηση δεν έχει τελειώσει"))

    def top(self):
        self._ready()
        return {"root": self.root, "bytes": self.total[0], "files": self.count[0], "when": self.latest[0], "drive": self.drive,
                "denied": self.denied, "cloud": self.cloud,
                "big": [{"name": name, "path": os.path.join(self._path(i), name), "bytes": space} for space, i, name in sorted(self.big, reverse=True) if space]}

    def rows(self, folder, start=0):
        """Φάκελοι και αρχεία μαζί, από το μεγαλύτερο. Τα αρχεία διαβάζονται τώρα, μόνο για αυτόν τον φάκελο."""
        self._ready()
        index = self._find(folder)
        if index is None:
            raise ValueError(T("Αυτός ο φάκελος δεν είναι στη μέτρηση. Μέτρησε ξανά."))
        rows = [(self.total[i], self.names[i], True, self.count[i], self.latest[i]) for i in self._inside(index)]
        try:
            rows += [(space, name, False, 0, when) for name, attributes, space, when, _ in entries(folder) if not attributes & DIRECTORY]
        except OSError:
            if not rows:
                raise ValueError(T("Τα Windows δεν επιτρέπουν να διαβάσω αυτόν τον φάκελο"))
        rows.sort(key=lambda r: (-r[0], r[1].lower()))
        start = max(0, int(start or 0))
        return {"rows": [{"path": os.path.join(folder, name), "name": name, "dir": is_dir, "bytes": space, "files": files, "when": when}
                         for space, name, is_dir, files, when in rows[start:start + PAGE]], "left": max(0, len(rows) - start - PAGE)}

    def show(self, path):
        """Ανοίγει τον Explorer, μόνο για κάτι που υπάρχει στη μέτρηση."""
        self._ready()
        if self._find(path) is not None:
            if not os.path.isdir(path):
                raise ValueError(T("Ο φάκελος δεν υπάρχει πια"))
            os.startfile(path)
        elif isinstance(path, str) and '"' not in path and self._find(os.path.dirname(path)) is not None and os.path.basename(path) not in ("", ".", ".."):
            if not os.path.isfile(path):
                raise ValueError(T("Το αρχείο δεν υπάρχει πια"))
            subprocess.Popen(f'explorer.exe /select,"{path}"')
        else:
            raise ValueError(T("Δεν υπάρχει στη μέτρηση"))
