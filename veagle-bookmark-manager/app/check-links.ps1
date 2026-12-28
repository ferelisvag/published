# Veagle Bookmark Manager - έλεγχος links. Έκδοση 2912 0330
# Διαβάζει το αρχείο σελιδοδεικτών, ζητά κάθε διεύθυνση και γράφει το link-results.json.
# Δεν αλλάζει και δεν σβήνει τίποτα.
param([string]$Path, [string]$OutFile)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}

# Ελληνικά σε ελληνικά Windows, αλλιώς αγγλικά
$en = (Get-UICulture).Name -notlike 'el*'
function T([string]$el, [string]$eng) { if ($en) { $eng } else { $el } }

if (-not $Path) {
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = T 'Διάλεξε το αρχείο σελιδοδεικτών' 'Choose the bookmarks file'
    $dlg.Filter = T 'Σελιδοδείκτες (*.html)|*.html;*.htm' 'Bookmarks (*.html)|*.html;*.htm'
    if ($dlg.ShowDialog() -ne 'OK') { Write-Host (T 'Δεν διάλεξες αρχείο. Τέλος.' 'You did not choose a file. The end.'); return }
    $Path = $dlg.FileName
}
if (-not $OutFile) { $OutFile = Join-Path $PSScriptRoot 'link-results.json' }

# Διευθύνσεις του υπολογιστή ή του τοπικού δικτύου δεν ελέγχονται
function Test-Public([Uri]$u) {
    if ($u.Scheme -ne 'http' -and $u.Scheme -ne 'https') { return $false }
    $h = $u.Host.ToLower()
    if ($h -notmatch '\.' -and $h -notmatch ':') { return $false }
    if ($h -match '\.(onion|i2p|local|lan|localhost|test|internal|home|hole)$') { return $false }
    if ($h -match '^(127\.|10\.|192\.168\.|169\.254\.|0\.)' -or $h -match '^172\.(1[6-9]|2\d|3[01])\.') { return $false }
    if ($h.Contains(':') -and $h -match '^\[?(::1|f[cd]|fe80)') { return $false }
    return $true
}

$text = [IO.File]::ReadAllText($Path, [Text.Encoding]::UTF8)
$seen = New-Object 'System.Collections.Generic.HashSet[string]'
$urls = @()
$skipped = 0
foreach ($m in [regex]::Matches($text, '<A\s[^>]*?HREF="([^"]*)"', 'IgnoreCase')) {
    $url = [Net.WebUtility]::HtmlDecode($m.Groups[1].Value)
    if (-not $seen.Add($url)) { continue }
    $u = $null
    if ([Uri]::TryCreate($url, [UriKind]::Absolute, [ref]$u) -and (Test-Public $u)) { $urls += $url } else { $skipped++ }
}

Write-Host ''
Write-Host (T '=== Veagle Bookmark Manager - έλεγχος links ===' '=== Veagle Bookmark Manager - link check ===') -ForegroundColor Red
Write-Host (T "Θα ελεγχθούν $($urls.Count) διευθύνσεις. Παραλείπονται $skipped (τοπικές, onion κ.λπ.)." "$($urls.Count) addresses will be checked. Skipped: $skipped (local, onion etc.).")
Write-Host ''
Write-Host (T 'Πριν συνεχίσεις, διάβασε:' 'Before you continue, read this:') -ForegroundColor Yellow
Write-Host (T ' * Ο υπολογιστής σου θα επισκεφθεί ΚΑΘΕ διεύθυνση. Οι ιστότοποι θα δουν τη διεύθυνση IP σου.' ' * Your computer will visit EVERY address. The websites will see your IP address.')
Write-Host (T ' * ΜΗΝ το τρέξεις σε δίκτυο δουλειάς: σελίδες ασφαλείας, torrent κ.λπ. μπορεί να χτυπήσουν συναγερμό.' ' * Do NOT run it on a work network: security pages, torrents etc. may set off an alarm.')
Write-Host (T ' * Αν κάποιος σελιδοδείκτης κάνει ενέργεια με ένα άνοιγμα (π.χ. διαγραφή από λίστα, αποσύνδεση),' ' * If a bookmark does something just by opening (e.g. unsubscribe, sign out),')
Write-Host (T '   σβήσε τον πρώτα από το αρχείο μέσα από τον browser.' '   delete it first from the file, inside the browser.')
Write-Host ''
if ((Read-Host (T 'Γράψε ΝΑΙ (ή NAI) και πάτα Enter για να ξεκινήσει' 'Type YES and press Enter to start')) -notmatch '^\s*(ναι|nai|yes)\s*$') { Write-Host (T 'Ακυρώθηκε. Δεν ελέγχθηκε τίποτα.' 'Cancelled. Nothing was checked.'); return }

$check = {
    param($url, $en)
    function T([string]$el, [string]$eng) { if ($en) { $eng } else { $el } }
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $status = 'unsure'; $reason = ''; $gone = $false
    foreach ($method in 'HEAD', 'GET') {
        $resp = $null
        try {
            $req = [Net.HttpWebRequest]::Create($url)
            $req.Method = $method
            $req.Timeout = 15000
            $req.AllowAutoRedirect = $true
            $req.UserAgent = 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) VeagleBookmarks'
            $req.Accept = 'text/html,*/*'
            $resp = $req.GetResponse()
            $status = 'ok'; $reason = T 'Ανοίγει' 'Opens'
        } catch {
            $ex = $_.Exception
            while ($ex -and -not ($ex -is [Net.WebException])) { $ex = $ex.InnerException }
            $code = 0
            if ($ex -and $ex.Response) { $code = [int]$ex.Response.StatusCode; $ex.Response.Close() }
            if ($code -eq 404 -or $code -eq 410) { $status = 'dead'; $reason = T "Η σελίδα δεν υπάρχει (κωδικός $code)" "The page does not exist (code $code)" }
            elseif ($code) { $status = 'unsure'; $reason = T "Ο ιστότοπος απάντησε με κωδικό $code" "The website answered with code $code" }
            elseif ($ex -and $ex.Status -eq 'NameResolutionFailure') { $status = 'dead'; $gone = $true; $reason = T 'Ο ιστότοπος δεν βρέθηκε' 'The website was not found' }
            elseif ($ex) { $status = 'unsure'; $reason = T "Δεν ολοκληρώθηκε η σύνδεση ($($ex.Status))" "The connection was not completed ($($ex.Status))" }
            else { $status = 'unsure'; $reason = T 'Άγνωστο σφάλμα' 'Unknown error' }
        } finally {
            if ($resp) { $resp.Close() }
        }
        if ($status -eq 'ok' -or $gone) { break }
    }
    [pscustomobject]@{ url = $url; status = $status; reason = $reason }
}

# Αν δεν υπάρχει διαδίκτυο, όλα θα φαίνονταν νεκρά, οπότε ελέγχουμε πρώτα
if ((& $check 'https://www.google.com' $en).status -ne 'ok' -and (& $check 'https://www.microsoft.com' $en).status -ne 'ok') {
    Write-Host (T 'Δεν φαίνεται να υπάρχει σύνδεση στο διαδίκτυο. Δοκίμασε ξανά αργότερα.' 'There seems to be no internet connection. Try again later.') -ForegroundColor Yellow
    return
}

[Net.ServicePointManager]::DefaultConnectionLimit = 64
$pool = [runspacefactory]::CreateRunspacePool(1, 12)
$pool.Open()
$jobs = foreach ($url in $urls) {
    $ps = [powershell]::Create()
    $ps.RunspacePool = $pool
    [void]$ps.AddScript($check.ToString()).AddArgument($url).AddArgument($en)
    [pscustomobject]@{ PS = $ps; Handle = $ps.BeginInvoke() }
}
$jobs = @($jobs)
$results = @()
$i = 0
foreach ($j in $jobs) {
    $results += $j.PS.EndInvoke($j.Handle)
    $j.PS.Dispose()
    $i++
    Write-Progress -Activity (T 'Έλεγχος links' 'Checking links') -Status (T "$i από $($jobs.Count)" "$i of $($jobs.Count)") -PercentComplete (100 * $i / $jobs.Count)
}
$pool.Close()

$json = [pscustomobject]@{ checked = (Get-Date -Format 's'); results = @($results) } | ConvertTo-Json -Depth 4
[IO.File]::WriteAllText($OutFile, $json, (New-Object Text.UTF8Encoding($false)))

Write-Host ''
Write-Host "$(T 'Ανοίγουν:      ' 'Open:          ')$(@($results | Where-Object status -eq 'ok').Count)"
Write-Host "$(T 'Δεν ανοίγουν:  ' 'Do not open:   ')$(@($results | Where-Object status -eq 'dead').Count)"
Write-Host "$(T 'Αβέβαια:       ' 'Uncertain:     ')$(@($results | Where-Object status -eq 'unsure').Count)"
Write-Host ''
Write-Host (T 'Έτοιμο. Φόρτωσε στη σελίδα (καρτέλα «Νεκρά links») το αρχείο:' 'Done. Load this file in the page (the Dead links tab):')
Write-Host $OutFile -ForegroundColor Green
