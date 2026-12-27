# Άδειες / Licences

Ο κώδικας αυτού του φακέλου έχει άδεια **MIT** (`LICENSE`).

Το έτοιμο `VeagleArgosPro.exe` περιέχει και βιβλιοθήκες τρίτων. Δύο από αυτές (x264, x265) έχουν άδεια GPL, οπότε το `.exe`
**ως σύνολο** διανέμεται με όρους **GNU GPL v3** (`GPL-3.0.txt`). Ο κώδικας για να το ξαναφτιάξεις είναι εδώ (`build.ps1`, `requirements.txt`).

*The code here is MIT. The ready-made .exe also bundles GPL libraries (x264, x265), so the .exe as a whole is distributed under the GNU GPL v3.
Everything needed to rebuild it is in this folder.*

| Τι | Άδεια | Κώδικας |
|---|---|---|
| Python, Tcl/Tk | PSF, Tcl/Tk | https://www.python.org |
| PyAV | BSD-3-Clause | https://github.com/PyAV-Org/PyAV |
| FFmpeg | LGPL v3+ | https://ffmpeg.org/download.html |
| x264 | GPL v2+ | https://code.videolan.org/videolan/x264 |
| x265 | GPL v2+ | https://bitbucket.org/multicoreware/x265_git |
| Οι υπόλοιπες βιβλιοθήκες του PyAV (dav1d, SVT-AV1, libvpx, opus, webp, vmaf κ.ά.) | BSD και συναφείς | https://github.com/PyAV-Org/pyav-ffmpeg |
| NumPy | BSD-3-Clause κ.ά. | https://github.com/numpy/numpy |
| Pillow | MIT-CMU | https://github.com/python-pillow/Pillow |
| sounddevice / PortAudio | MIT | https://github.com/spatialaudio/python-sounddevice |
| pytapo | MIT | https://github.com/JurajNyiri/pytapo |
| requests, aiohttp, aiofiles, cryptography, rtp | Apache-2.0 (το cryptography και BSD) | https://pypi.org |
| urllib3, pycryptodome, idna, charset-normalizer | MIT / BSD | https://pypi.org |
| certifi | MPL-2.0 | https://github.com/certifi/python-certifi |
| PyInstaller (εκκινητής) | GPL v2+ με εξαίρεση για τα προγράμματα που φτιάχνει | https://pyinstaller.org |

Το `python-kasa` (GPL v3), που ζητά το pytapo, δεν χρησιμοποιείται και δεν μπαίνει στο `.exe`.
