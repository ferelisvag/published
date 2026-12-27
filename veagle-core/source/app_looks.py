"""Όσα αλλάζει το Veagle Core στα αντίγραφα του Veagle PC Pulse και του Veagle Toolkit.

Το Eye ανοίγει με το θέμα HUD και έχει στο κέντρο το κεφάλι του αετού. Και τα δύο εξηγούν τα κουμπιά τους (web/tips.js, looks/).
Το τρέχει το update_apps.py μετά από κάθε ανανέωση από το published. Ό,τι υπάρχει ήδη δεν μπαίνει δεύτερη φορά.
"""
import json
import os
import re
import shutil

# Από το λογότυπο (02-eagle-shield.svg): πρώτα το κεφάλι, μετά το μάτι.
HEAD = ('''<path class="hd" transform="matrix(1,0,0,-1,458.4199,312.9683)" d="M0 0C1.423-.761 4.641 1.067 4.82 2.565 4.889 3.14 4.43 3.219 4.137 3.339-.154 5.097-4.343 5.015-8.868 2.505-5.496 1.778-2.621 1.401 0 0M4.461-24.124C3.747-31.417 3.755-38.767 8.426-44.775 11.103-48.218 11.947-51.813 12.404-55.797 12.449-56.189 12.55-56.573 12.606-56.963 13.213-61.196 13.816-65.427 14.469-70 13.721-69.61 13.375-69.442 13.041-69.254-6.794-58.022-24.852-44.455-40.853-28.192-44.739-24.244-44.735-24.24-41.191-20.112-45.928-22.048-49.419-25.675-53.105-29.079-49.427-11.791-38.637-1.38-21.871 3.27-21.899 3.277-21.928 3.286-22.246 3.377-26.007 3.252-29.675 1.857-33.332 .263-36.877-1.283-40.126-3.345-43.546-5.646-43.51-5.02-43.55-4.844-43.483-4.731-43.283-4.394-43.06-4.063-42.811-3.761-37.107 3.144-30.561 8.803-21.755 11.526-11.713 14.632-1.998 13.894 7.489 9.625 9.64 8.657 11.839 7.333 12.624 4.96 13.186 3.265 14.155 2.693 15.69 2.235 20.545 .789 24.807-1.491 26.398-6.803 27.611-10.853 27.262-14.762 24.955-18.396 24.703-18.794 24.37-19.267 23.859-19.19 23.146-19.083 23.488-18.486 23.491-18.054 23.508-15.292 21.878-13.549 19.539-12.719 14.738-11.015 9.99-11.357 5.493-13.914 .015-17.03-2.461-22.267-4.092-27.952-5.484-32.805-6.177-37.788-5.015-42.427-5.053-37.699-4.475-32.651-2.525-27.803-.571-22.948 2.479-18.93 6.335-15.427 5.542-18.373 4.75-21.183 4.461-24.124" fill-rule="evenodd" stroke="none"/><path class="ey" transform="matrix(1,0,0,-1,449.5518,310.4629)" d="M0 0C3.372-.727 6.247-1.104 8.868-2.505 10.291-3.266 13.509-1.438 13.688 .06 13.757 .634 13.298 .714 13.005 .834 8.714 2.592 4.525 2.51 0 0" fill-rule="evenodd" stroke="none"/>''')
CORE = ('<g class="core"><circle cx="300" cy="300" r="86" stroke-width="2" opacity=".9"/></g>'
        '<g class="eagle" transform="translate(300 300) scale(1.38) translate(-445 -340)">'
        '<circle class="eyeglow" cx="456.5" cy="311.5" r="15" fill="url(#eyered)" stroke="none"/>' + HEAD + '</g></svg>')
GLOW = ('<defs><radialGradient id="eyered"><stop offset="0" stop-color="#ff1e38"/><stop offset=".45" stop-color="#ff1e38" stop-opacity=".45"/>'
        '<stop offset="1" stop-color="#ff1e38" stop-opacity="0"/></radialGradient></defs>')
CSS = """
/* ---------- Ο αετός στο κέντρο του HUD ---------- */
#hudfx{opacity:1}#hudfx .r,#hudfx .core{opacity:.5}
/* Στη Σύνοψη οι κάρτες είναι πάνω: το μάτι κατεβαίνει για να φαίνεται. Αλλού μένει αχνό, πίσω από τους πίνακες. */
body:has(#v-home:not(.hide)) #hudfx{top:64%;width:min(68vmin,680px);height:min(68vmin,680px)}
body:not(:has(#v-home:not(.hide))) #hudfx .eagle{opacity:.3}
#hudfx .hd{fill:#d6f6ff;opacity:.82;filter:drop-shadow(0 0 5px rgba(25,227,255,.6))}
#hudfx .ey{fill:#ff1e38;stroke:#ff1e38;stroke-width:1.6;filter:drop-shadow(0 0 3px #ff1e38)}
#hudfx .eyeglow{animation:eyeglow 3.2s ease-in-out infinite}
.dock button::after{display:none}  /* τη θέση του παίρνει το tips.js, με πλήρη εξήγηση */
@keyframes eyeglow{0%,100%{opacity:.55}50%{opacity:1}}
@media (prefers-reduced-motion:reduce){#hudfx .eyeglow{animation:none}}
"""

EYE_LAST = '<script src="js/app.js"></script>'


def change(path, pairs):
    with open(path, encoding="utf-8", newline="") as fp:
        text = fp.read()
    windows = "\r\n" in text
    text = text.replace("\r\n", "\n")
    for old, new in pairs:
        if text.count(old) != 1:
            raise SystemExit(f"Η εφαρμογή άλλαξε και η αλλαγή του Veagle Core δεν ταιριάζει πια: {path}, {old[:60]}")
        text = text.replace(old, new)
    with open(path, "w", encoding="utf-8", newline="\r\n" if windows else "") as fp:
        fp.write(text)


def eye_look(eye):
    script, style = os.path.join(eye, "static", "js", "app.js"), os.path.join(eye, "static", "css", "style.css")
    with open(script, encoding="utf-8") as fp:
        text = fp.read()
    if 'class="eagle"' in text:
        return
    start = text.index('<g class="core">')
    old = text[start:text.index("</svg>", start) + 6]
    change(script, [(old, CORE), ('fill="none" stroke="#19e3ff"><g class="r r1">', 'fill="none" stroke="#19e3ff">' + GLOW + '<g class="r r1">'),
                    ('else setTheme("classic", false); } catch (_) {}', 'else setTheme("hud", false); } catch (_) { setTheme("hud", false); }')])
    change(os.path.join(eye, "static", "js", "extra.js"), [('setTheme("classic", true); applyPrefs()', 'setTheme("hud", true); applyPrefs()')])
    with open(style, "a", encoding="utf-8", newline="") as fp:
        fp.write(CSS)


# Τα ονόματα των θυρών τα στέλνει το veagle_eye.py μόνο στα ελληνικά.
PORTS = {
    "FTP (αρχεία)": "FTP (files)", "SSH (απομακρυσμένη σύνδεση)": "SSH (remote access)", "Email (αποστολή)": "Email (sending)",
    "DNS (μετατροπή ονομάτων)": "DNS (name lookup)", "Ιστοσελίδα (HTTP)": "Web page (HTTP)", "Email (λήψη)": "Email (receiving)",
    "Ώρα (NTP)": "Time (NTP)", "Windows κοινή χρήση": "Windows sharing", "LDAP (κατάλογος)": "LDAP (directory)",
    "Ασφαλής ιστοσελίδα (HTTPS)": "Secure web page (HTTPS)", "Windows κοινή χρήση αρχείων": "Windows file sharing", "Email (ασφαλής)": "Email (secure)",
    "Email (IMAP ασφαλές)": "Email (secure IMAP)", "Email (POP3 ασφαλές)": "Email (secure POP3)", "Βάση δεδομένων SQL Server": "SQL Server database",
    "Βάση δεδομένων MySQL": "MySQL database", "Απομακρυσμένη επιφάνεια εργασίας": "Remote desktop", "Μηνύματα (XMPP)": "Messages (XMPP)",
    "mDNS (εύρεση συσκευών)": "mDNS (finding devices)", "Βάση δεδομένων PostgreSQL": "PostgreSQL database", "VNC (απομακρυσμένη οθόνη)": "VNC (remote screen)",
    "Ιστοσελίδα (εναλλακτική)": "Web page (alternative)", "Ασφαλής ιστοσελίδα (εναλλακτική)": "Secure web page (alternative)", "Παιχνίδια (Steam)": "Games (Steam)",
}


def eye_language(eye):
    """Το Veagle Core βάζει τη γλώσσα στη διεύθυνση (&lang=). Μετά ισχύει ό,τι διαλέξεις μέσα στο Eye."""
    path = os.path.join(eye, "static", "js", "i18n.js")
    with open(path, encoding="utf-8") as fp:
        if '.get("lang")' in fp.read():
            return
    change(path, [('let LANG = "el";', 'let LANG = "el";\ntry { const q = new URLSearchParams(location.search), l = q.get("lang"); if (l === "en" || l === "el") { localStorage.setItem("veagleeye.lang", l); q.delete("lang"); '
                   'history.replaceState(null, "", "?" + q + location.hash); } } catch (_) {}'),
                  ("function t(key, vars) {", "const PORTS_EN = " + json.dumps(PORTS, ensure_ascii=False) + ';\nconst portWords = (v) => (LANG === "en" && PORTS_EN[v]) || v;\nfunction t(key, vars) {')])
    change(os.path.join(eye, "static", "js", "app.js"), [("ingest(JSON.parse(e.data))", 'ingest(JSON.parse(e.data, (k, v) => (k === "what" ? portWords(v) : v)))')])
    change(os.path.join(eye, "static", "js", "extra.js"), [('PORTDICT[p][L()] : fallback || "")', 'PORTDICT[p][L()] : portWords(fallback || ""))')])
    change(os.path.join(eye, "veagle_eye.py"), [('"Μη επιτρεπτή διεύθυνση."', '"Μη επιτρεπτή διεύθυνση. / Address not allowed."'),
                                                ('από το εικονίδιο του Veagle PC Pulse."', 'από το εικονίδιο του Veagle PC Pulse. / The code is missing. Open the page from the Veagle PC Pulse icon."')])


def tips(page, scripts, after, own):
    """Βάζει το κοινό tips.js και τις εξηγήσεις της εφαρμογής, μετά από το τελευταίο script της σελίδας."""
    here = os.path.dirname(os.path.abspath(__file__))
    shutil.copyfile(os.path.join(here, "web", "tips.js"), os.path.join(scripts, "tips.js"))
    shutil.copyfile(os.path.join(here, "looks", own), os.path.join(scripts, "my-tips.js"))
    with open(page, encoding="utf-8") as fp:
        if "my-tips.js" in fp.read():
            return
    change(page, [(after, after + "".join("\n" + after.replace(after.split('"')[1].split("/")[-1], name) for name in ("tips.js", "my-tips.js")))])


GREEK = re.compile("[\u0370-\u03ff\u1f00-\u1fff]")


def toolkit_language(toolkit):
    """Κουμπί γλώσσας στο Toolkit. Το ίδιο παράθυρο συνεχίζει με το άλλο veagle.ps1, στην ίδια διεύθυνση, οπότε η σελίδα απλώς ανανεώνεται."""
    server, web = os.path.join(toolkit, "veagle.ps1"), os.path.join(toolkit, "web")
    with open(server, encoding="utf-8") as fp:
        if "$Listener" in fp.read():
            return
    change(server, [
        ("    [switch]$NoBrowser\n)", "    [switch]$NoBrowser,\n    $Listener,        # used only by the language button: the open port and the code carry over\n    [string]$Token\n)"),
        ("$webDir = Join-Path $root 'web'\n", "$webDir = Join-Path $root 'web'\n$otherLanguage = Join-Path $root 'en\\veagle.ps1'\n\n"
         "# First start: English, unless Windows is set to Greek. The button on the page changes it.\n"
         "if (-not $Listener -and -not $NoBrowser -and $PSUICulture -notlike 'el*' -and $PSCulture -notlike 'el*' -and (Test-Path -LiteralPath $otherLanguage)) {\n"
         "    & $otherLanguage -Port $Port\n    return\n}\n"),
        ("$token = -join ($rand | ForEach-Object { $_.ToString('x2') })\n", "if (-not $Token) { $Token = -join ($rand | ForEach-Object { $_.ToString('x2') }) }\n"),
        ("$listener = $null\nforeach ($try in $Port..($Port + 9)) {\n", "foreach ($try in $Port..($Port + 9)) {\n    if ($Listener) { break }\n"),
        ("sniff/(start|stop|clear))$'", "sniff/(start|stop|clear)|language)$'"),
        ("if (-not $NoBrowser) { try { Start-Process $url } catch {} }\n", "if (-not $NoBrowser) { try { Start-Process $url } catch {} }\n$switchLanguage = $false\n"),
        ("        } elseif ($path.StartsWith('/api/')) {", "        } elseif ($path -ceq '/api/language') {\n            $switchLanguage = Test-Path -LiteralPath $otherLanguage\n"
         "            Write-Response $stream 200 'OK' 'application/json; charset=utf-8' ([System.Text.Encoding]::UTF8.GetBytes('{\"ok\":true}'))\n        } elseif ($path.StartsWith('/api/')) {"),
        ("        try { $client.Close() } catch {}\n    }\n}", "        try { $client.Close() } catch {}\n    }\n    if ($switchLanguage) { & $otherLanguage -Port $Port -NoBrowser -Listener $listener -Token $token; return }\n}"),
    ])
    change(os.path.join(web, "index.html"), [('alt=""><b>Veagle</b>\n', 'alt=""><b>Veagle</b>\n    <button id="lang" class="ghost" type="button" lang="en">English</button>\n')])
    change(os.path.join(web, "app.js"), [("/* ------------------------------------------------------- boot */\n", """/* ------------------------------------------------------- γλώσσα */
$("#lang").onclick = async () => {
  if (REPORT.size && !confirm("Η αναφορά που έχεις μαζέψει θα αδειάσει. Να αλλάξει η γλώσσα;")) return;
  $("#lang").disabled = true;
  try { await api("/api/language", { method: "POST" }); REPORT.clear(); location.reload(); }
  catch (e) { $("#lang").disabled = false; alert(e.message); }
};

/* ------------------------------------------------------- boot */
""")])
    with open(os.path.join(web, "style.css"), encoding="utf-8", newline="") as fp:
        end = "\r\n" if "\r\n" in fp.read() else "\n"
    with open(os.path.join(web, "style.css"), "a", encoding="utf-8", newline=end) as fp:
        fp.write("#lang{margin-left:auto;padding:3px 9px;font-size:12px}\n")


def code(line, script):
    """Η γραμμή χωρίς τα ελληνικά σχόλια."""
    start = line.strip()
    if not GREEK.search(line):
        return line
    if start.startswith("#" if script else ("//", "/*", "Καθαρές συναρτήσεις")):
        return "*/\n" if start.endswith("*/") and not start.startswith("/*") else "/*\n" if start.startswith("/*") and "*/" not in start else "\n"
    return re.sub(r"\s{2,}#\s[^'\"]*$" if script else r"\s+//\s.*$", "", line.rstrip("\r\n")) + "\n"


def english(toolkit):
    """Φτιάχνει το toolkit/en: το ίδιο πρόγραμμα με τα κείμενα του looks/toolkit-en.json στη θέση των ελληνικών.
    Ο κώδικας συγκρίνει μερικά από αυτά, γι' αυτό αλλάζουν παντού μαζί (veagle.ps1 και σελίδα)."""
    with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "looks", "toolkit-en.json"), encoding="utf-8") as fp:
        words = sorted(json.load(fp).items(), key=lambda pair: -len(pair[0]))
    target, left = os.path.join(toolkit, "en"), []
    shutil.rmtree(target, ignore_errors=True)
    shutil.copytree(os.path.join(toolkit, "web"), os.path.join(target, "web"))
    shutil.copyfile(os.path.join(toolkit, "veagle.ps1"), os.path.join(target, "veagle.ps1"))
    extra = {"veagle.ps1": [("$root   = $PSScriptRoot", "$root   = Split-Path $PSScriptRoot"), ("Join-Path $root 'web'", "Join-Path $PSScriptRoot 'web'"),
                            ("Join-Path $root 'en\\veagle.ps1'", "Join-Path $root 'veagle.ps1'"),
                            ("if (-not $Listener -and -not $NoBrowser -and $PSUICulture", "if ($false -and $PSUICulture")],
             "web/index.html": [('<html lang="el">', '<html lang="en">'),
                                ('type="button" lang="en">English<', 'type="button" lang="el">' + "".join(f"&#{ord(c)};" for c in "Ελληνικά") + "<")],
             "web/app.js": [('<html lang="el">', '<html lang="en">'), ('""), "el", {', '""), "en", {'), ('toLocaleString("el")', 'toLocaleString("en")'),
                            ('replace(/;$/, "")', 'replace(/\\?$/, "")'), ("veagle-anafora-", "veagle-report-")],
             "web/safe.js": [], "web/my-tips.js": []}
    for name, pairs in extra.items():
        path = os.path.join(target, *name.split("/"))
        change(path, pairs)
        with open(path, encoding="utf-8", newline="") as fp:
            windows = "\r\n" in fp.read()
        with open(path, encoding="utf-8") as fp:
            text = "".join(code(line, name.endswith("ps1")) for line in fp)
        text = text.replace('"el-GR"', '"en-GB"')
        for greek, other in words:
            text = text.replace(greek, other)
        left += [f"{name}: {line.strip()[:160]}" for line in text.splitlines() if GREEK.search(line)]
        with open(path, "w", encoding="utf-8", newline="\r\n" if windows else "") as fp:
            fp.write(text)
    if left:
        raise SystemExit("Λείπουν αγγλικά από το looks/toolkit-en.json:\n" + "\n".join(left))


def apply(apps):
    eye, toolkit = os.path.join(apps, "eye"), os.path.join(apps, "toolkit")
    eye_look(eye)
    eye_language(eye)
    static, web = os.path.join(eye, "static"), os.path.join(toolkit, "web")
    tips(os.path.join(static, "index.html"), os.path.join(static, "js"), EYE_LAST, "eye-tips.js")
    tips(os.path.join(web, "index.html"), web, '<script src="app.js"></script>', "toolkit-tips.js")
    toolkit_language(toolkit)
    english(toolkit)


if __name__ == "__main__":
    apply(os.path.join(os.path.dirname(os.path.abspath(__file__)), "apps"))
