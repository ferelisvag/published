"""Τι είναι στ' αλήθεια ένα αρχείο, από το περιεχόμενό του και όχι από το όνομα."""
import zipfile

# σωστή κατάληξη → όσες ακόμη είναι σωστές για το ίδιο είδος
SAME = {".jpg": {".jpeg", ".jfif", ".jpe", ".mpo", ".thm"}, ".png": {".apng"}, ".gif": set(), ".webp": set(), ".bmp": {".dib"}, ".pdf": {".ai"}, ".heic": {".heif", ".hif"},
        ".avif": set(), ".mp4": {".m4v", ".m4a", ".m4b", ".mov", ".3gp", ".insv", ".lrv", ".f4v"}, ".mov": {".qt", ".mp4"}, ".mkv": {".webm", ".mka", ".mks"}, ".avi": set(), ".wav": set(),
        ".mp3": set(), ".flac": set(), ".ogg": {".oga", ".ogv", ".opus", ".ogx"}, ".rar": {".cbr"}, ".7z": {".cb7"}, ".docx": {".docm", ".dotx", ".dotm"}, ".xlsx": {".xlsm", ".xltx", ".xltm", ".xlam", ".xlsb"},
        ".pptx": {".pptm", ".potx", ".ppsx", ".ppsm", ".potm"}, ".odt": {".ott"}, ".ods": {".ots"}, ".odp": {".otp"}, ".epub": set(), ".psd": {".psb"}}
KNOWN = set(SAME).union(*SAME.values())


def real(path):
    """Η σωστή κατάληξη, ή None αν δεν είμαι σίγουρος."""
    with open(path, "rb") as fp:
        h = fp.read(4100)
    if h[:3] == b"\xff\xd8\xff":
        return ".jpg"
    for magic, ext in ((b"\x89PNG\r\n\x1a\n", ".png"), (b"GIF87a", ".gif"), (b"GIF89a", ".gif"), (b"%PDF-", ".pdf"), (b"8BPS", ".psd"), (b"Rar!\x1a\x07", ".rar"),
                       (b"7z\xbc\xaf\x27\x1c", ".7z"), (b"fLaC", ".flac"), (b"OggS", ".ogg"), (b"ID3", ".mp3"), (b"\x1a\x45\xdf\xa3", ".mkv")):
        if h.startswith(magic):
            return ext
    if h[:2] == b"BM" and int.from_bytes(h[2:6], "little") and h[6:10] == b"\0\0\0\0":
        return ".bmp"
    if h[:4] == b"RIFF":
        return {b"WEBP": ".webp", b"AVI ": ".avi", b"WAVE": ".wav"}.get(h[8:12])
    if h[4:8] == b"ftyp":
        brand = h[8:12]
        if brand in (b"heic", b"heix", b"mif1", b"msf1", b"hevc", b"heim", b"heis"):
            return ".heic" if brand != b"mif1" or b"avif" not in h[8:64] else ".avif"
        return {b"avif": ".avif", b"avis": ".avif", b"qt  ": ".mov", b"crx ": None}.get(brand, ".mp4")
    if h[:4] == b"PK\x03\x04":
        try:
            with zipfile.ZipFile(path) as z:
                names = set(z.namelist())
                if "mimetype" in names:
                    kind = z.read("mimetype")[:80].decode("ascii", "ignore").strip()
                    return {"application/epub+zip": ".epub", "application/vnd.oasis.opendocument.text": ".odt", "application/vnd.oasis.opendocument.spreadsheet": ".ods",
                            "application/vnd.oasis.opendocument.presentation": ".odp"}.get(kind)
                if "[Content_Types].xml" in names:
                    return next((ext for part, ext in (("word/document.xml", ".docx"), ("xl/workbook.xml", ".xlsx"), ("ppt/presentation.xml", ".pptx")) if part in names), None)
        except Exception:
            return None
    return None
