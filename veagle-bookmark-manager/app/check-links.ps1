# Veagle Bookmark Manager - έλεγχος links. Έκδοση 2812 0051
# Διαβάζει το αρχείο σελιδοδεικτών, ζητά κάθε διεύθυνση και γράφει το link-results.json.
# Δεν αλλάζει και δεν σβήνει τίποτα.
param([string]$Path, [string]$OutFile)

$ErrorActionPreference = 'Stop'
try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch {}

if (-not $Path) {
    Add-Type -AssemblyName System.Windows.Forms
    $dlg = New-Object System.Windows.Forms.OpenFileDialog
    $dlg.Title = 'Διάλεξε το αρχείο σελιδοδεικτών'
    $dlg.Filter = 'Σελιδοδείκτες (*.html)|*.html;*.htm'
    if ($dlg.ShowDialog() -ne 'OK') { Write-Host 'Δεν διάλεξες αρχείο. Τέλος.'; return }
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
Write-Host '=== Veagle Bookmark Manager - έλεγχος links ===' -ForegroundColor Red
Write-Host "Θα ελεγχθούν $($urls.Count) διευθύνσεις. Παραλείπονται $skipped (τοπικές, onion κ.λπ.)."
Write-Host ''
Write-Host 'Πριν συνεχίσεις, διάβασε:' -ForegroundColor Yellow
Write-Host ' * Ο υπολογιστής σου θα επισκεφθεί ΚΑΘΕ διεύθυνση. Οι ιστότοποι θα δουν τη διεύθυνση IP σου.'
Write-Host ' * ΜΗΝ το τρέξεις σε δίκτυο δουλειάς: σελίδες ασφαλείας, torrent κ.λπ. μπορεί να χτυπήσουν συναγερμό.'
Write-Host ' * Αν κάποιος σελιδοδείκτης κάνει ενέργεια με ένα άνοιγμα (π.χ. διαγραφή από λίστα, αποσύνδεση),'
Write-Host '   σβήσε τον πρώτα από το αρχείο μέσα από τον browser.'
Write-Host ''
if ((Read-Host 'Γράψε ΝΑΙ (ή NAI) και πάτα Enter για να ξεκινήσει') -notmatch '^\s*(ναι|nai)\s*$') { Write-Host 'Ακυρώθηκε. Δεν ελέγχθηκε τίποτα.'; return }

$check = {
    param($url)
    [Net.ServicePointManager]::SecurityProtocol = [Net.ServicePointManager]::SecurityProtocol -bor [Net.SecurityProtocolType]::Tls12
    $status = 'unsure'; $reason = ''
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
            $status = 'ok'; $reason = 'Ανοίγει'
        } catch {
            $ex = $_.Exception
            while ($ex -and -not ($ex -is [Net.WebException])) { $ex = $ex.InnerException }
            $code = 0
            if ($ex -and $ex.Response) { $code = [int]$ex.Response.StatusCode; $ex.Response.Close() }
            if ($code -eq 404 -or $code -eq 410) { $status = 'dead'; $reason = "Η σελίδα δεν υπάρχει (κωδικός $code)" }
            elseif ($code) { $status = 'unsure'; $reason = "Ο ιστότοπος απάντησε με κωδικό $code" }
            elseif ($ex -and $ex.Status -eq 'NameResolutionFailure') { $status = 'dead'; $reason = 'Ο ιστότοπος δεν βρέθηκε' }
            elseif ($ex) { $status = 'unsure'; $reason = "Δεν ολοκληρώθηκε η σύνδεση ($($ex.Status))" }
            else { $status = 'unsure'; $reason = 'Άγνωστο σφάλμα' }
        } finally {
            if ($resp) { $resp.Close() }
        }
        if ($status -eq 'ok' -or $reason -eq 'Ο ιστότοπος δεν βρέθηκε') { break }
    }
    [pscustomobject]@{ url = $url; status = $status; reason = $reason }
}

# Αν δεν υπάρχει διαδίκτυο, όλα θα φαίνονταν νεκρά, οπότε ελέγχουμε πρώτα
if ((& $check 'https://www.google.com').status -ne 'ok' -and (& $check 'https://www.microsoft.com').status -ne 'ok') {
    Write-Host 'Δεν φαίνεται να υπάρχει σύνδεση στο διαδίκτυο. Δοκίμασε ξανά αργότερα.' -ForegroundColor Yellow
    return
}

[Net.ServicePointManager]::DefaultConnectionLimit = 64
$pool = [runspacefactory]::CreateRunspacePool(1, 12)
$pool.Open()
$jobs = foreach ($url in $urls) {
    $ps = [powershell]::Create()
    $ps.RunspacePool = $pool
    [void]$ps.AddScript($check.ToString()).AddArgument($url)
    [pscustomobject]@{ PS = $ps; Handle = $ps.BeginInvoke() }
}
$jobs = @($jobs)
$results = @()
$i = 0
foreach ($j in $jobs) {
    $results += $j.PS.EndInvoke($j.Handle)
    $j.PS.Dispose()
    $i++
    Write-Progress -Activity 'Έλεγχος links' -Status "$i από $($jobs.Count)" -PercentComplete (100 * $i / $jobs.Count)
}
$pool.Close()

$json = [pscustomobject]@{ checked = (Get-Date -Format 's'); results = @($results) } | ConvertTo-Json -Depth 4
[IO.File]::WriteAllText($OutFile, $json, (New-Object Text.UTF8Encoding($false)))

Write-Host ''
Write-Host "Ανοίγουν:      $(@($results | Where-Object status -eq 'ok').Count)"
Write-Host "Δεν ανοίγουν:  $(@($results | Where-Object status -eq 'dead').Count)"
Write-Host "Αβέβαια:       $(@($results | Where-Object status -eq 'unsure').Count)"
Write-Host ''
Write-Host "Έτοιμο. Φόρτωσε στη σελίδα (καρτέλα «Νεκρά links») το αρχείο:"
Write-Host $OutFile -ForegroundColor Green
