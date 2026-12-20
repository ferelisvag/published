#requires -Version 7.0
<#
    Veagle — local network & system toolkit, served as a local web app.
    Backend: PowerShell 7 over a tiny TcpListener HTTP server bound to 127.0.0.1 only.
    No external executables, no install. Some tools need Administrator (marked in the UI).

    Usage:  pwsh -File veagle.ps1            (opens http://127.0.0.1:8642/<random code>/)
            pwsh -File veagle.ps1 -Port 9000 -NoBrowser
#>
[CmdletBinding()]
param(
    [int]$Port = 8642,
    [switch]$NoBrowser,
    $Listener,        # used only by the language button: the open port and the code carry over
    [string]$Token
)

$ErrorActionPreference = 'Stop'
$root   = $PSScriptRoot
$webDir = Join-Path $root 'web'
$otherLanguage = Join-Path $root 'en\veagle.ps1'

# First start: English, unless Windows is set to Greek. The button on the page changes it.
if (-not $Listener -and -not $NoBrowser -and $PSUICulture -notlike 'el*' -and $PSCulture -notlike 'el*' -and (Test-Path -LiteralPath $otherLanguage)) {
    & $otherLanguage -Port $Port
    return
}

# ---------------------------------------------------------------- native helpers
try {
    Add-Type -Path (Join-Path $root 'lib\Native.cs') -ReferencedAssemblies @(
        'System.Net.Primitives','System.Net.NetworkInformation','System.Runtime.InteropServices',
        'System.Collections','System.Text.Encoding.Extensions','System.Threading','System.Threading.Thread','System.Net.Sockets'
    ) -WarningAction SilentlyContinue
    $script:NativeOk = $true
} catch {
    Write-Warning "Native helpers failed to compile: $($_.Exception.Message)"
    Write-Warning "Wi-Fi, shares and the packet sniffer will be unavailable; the rest still works."
    $script:NativeOk = $false
}

$script:IsAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)

# Ως διαχειριστής, modules φορτώνονται μόνο από φακέλους όπου δεν γράφουν απλοί χρήστες.
if ($script:IsAdmin -and $env:SystemRoot) {
    $env:PSModulePath = (@($env:PSModulePath -split ';' | Where-Object { $_ -like "$env:ProgramFiles*" -or $_ -like "$env:SystemRoot*" }) -join ';')
}

# ---------------------------------------------------------------- helpers
function Get-ProcessMap {
    $map = @{}
    foreach ($p in Get-Process -ErrorAction SilentlyContinue) {
        if (-not $map.ContainsKey($p.Id)) {
            $path = $null; try { $path = $p.Path } catch {}
            $map[$p.Id] = [pscustomobject]@{ Name = $p.ProcessName; Path = $path }
        }
    }
    $map
}

function Ok  ($data)              { @{ ok = $true;  data = $data } }
function Err ($msg, $code = 500)  { @{ ok = $false; error = "$msg"; status = $code } }

# ---------------------------------------------------------------- tool: ports
function Format-Created ($d) { if ($d -and $d.Year -gt 1970) { $d.ToString('yyyy-MM-dd HH:mm:ss') } else { $null } }
function Tool-Ports {
    $procs = Get-ProcessMap
    $rows  = [System.Collections.Generic.List[object]]::new()

    foreach ($c in Get-NetTCPConnection -ErrorAction SilentlyContinue) {
        $p = $procs[[int]$c.OwningProcess]
        $name = if ([int]$c.OwningProcess -eq 0 -and "$($c.State)" -eq 'TimeWait') { '(κλείνει η σύνδεση)' } else { $p.Name }
        $rows.Add([pscustomobject]@{
            Protocol = 'TCP'; State = "$($c.State)"
            LocalAddress = $c.LocalAddress; LocalPort = $c.LocalPort
            RemoteAddress = $c.RemoteAddress; RemotePort = $c.RemotePort
            PID = [int]$c.OwningProcess; Process = $name; Path = $p.Path
            Created = Format-Created $c.CreationTime
        })
    }
    foreach ($u in Get-NetUDPEndpoint -ErrorAction SilentlyContinue) {
        $p = $procs[[int]$u.OwningProcess]
        $rows.Add([pscustomobject]@{
            Protocol = 'UDP'; State = ''
            LocalAddress = $u.LocalAddress; LocalPort = $u.LocalPort
            RemoteAddress = '*'; RemotePort = 0
            PID = [int]$u.OwningProcess; Process = $p.Name; Path = $p.Path
            Created = Format-Created $u.CreationTime
        })
    }
    Ok $rows
}

function Tool-PortsKill ($body) {
    $procId = [int]$body.pid
    if ($procId -le 4) { return Err "Refusing to kill system process $procId" 400 }
    try { Stop-Process -Id $procId -Force -ErrorAction Stop; Ok @{ killed = $procId } }
    catch { Err $_.Exception.Message }
}

function Tool-PortsClose ($body) {
    if (-not $script:NativeOk) { return Err "Native helper unavailable" 500 }
    $rc = [Veagle.TcpCloser]::Close([string]$body.local, [int]$body.lport, [string]$body.remote, [int]$body.rport)
    if ($rc -eq 0) { Ok @{ closed = $true } }
    elseif ($rc -eq 5) { Err "Access denied — closing a TCP connection needs Administrator." 403 }
    else { Err "SetTcpEntry returned $rc" }
}

# ---------------------------------------------------------------- tool: ping
function Tool-Ping ($q) {
    $hosts = @(($q.hosts -split '[,\s]+') | Where-Object { $_ })
    if (-not $hosts) { return Err "No hosts" 400 }
    $count   = [int]($q.count   ?? 1); if ($count -lt 1) { $count = 1 } elseif ($count -gt 10) { $count = 10 }
    $timeout = [int]($q.timeout ?? 2); if ($timeout -lt 1) { $timeout = 1 } elseif ($timeout -gt 10) { $timeout = 10 }
    $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($h in $hosts) {
        $okN = 0; $failN = 0; $sum = 0.0; $last = $null; $addr = $null; $ttl = $null
        for ($i = 0; $i -lt $count; $i++) {
            try {
                $r = Test-Connection -TargetName $h -Count 1 -TimeoutSeconds $timeout -ErrorAction Stop
                if ("$($r.Status)" -ne 'Success') { $failN++; continue }
                $okN++
                $lat = [double]$r.Latency; $sum += $lat; $last = $lat
                $addr = "$($r.Address)"
                if ($r.Reply) { $ttl = $r.Reply.Options.Ttl }
            } catch { $failN++ }
        }
        $rows.Add([pscustomobject]@{
            Host = $h; Address = $addr; Success = $okN; Failed = $failN
            LastMs = $last; AvgMs = if ($okN) { [math]::Round($sum / $okN, 1) } else { $null }
            TTL = $ttl; Status = if ($okN) { 'Reply' } else { 'No reply' }
        })
    }
    Ok $rows
}

# ---------------------------------------------------------------- tool: resolver
function Tool-Resolve ($q) {
    $items = @(($q.items -split '[,\s]+') | Where-Object { $_ })
    if (-not $items) { return Err "No items" 400 }
    $wantMac = ($q.mac -eq 'true')
    $neigh = @{}
    if ($wantMac) { foreach ($n in Get-NetNeighbor -ErrorAction SilentlyContinue) { $neigh["$($n.IPAddress)"] = "$($n.LinkLayerAddress)" } }
    $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($it in $items) {
        $isIp = [System.Net.IPAddress]::TryParse($it, [ref]([System.Net.IPAddress]$null))
        $name = $null; $addrs = $null; $err = $null
        try {
            if ($isIp) {
                $r = Resolve-DnsName -Name $it -Type PTR -ErrorAction Stop
                $name = ($r | Where-Object NameHost | Select-Object -First 1).NameHost
            } else {
                $r = Resolve-DnsName -Name $it -ErrorAction Stop
                $addrs = ($r | Where-Object { $_.IPAddress } | Select-Object -Expand IPAddress) -join ', '
            }
        } catch { $err = $_.Exception.Message }
        $rows.Add([pscustomobject]@{
            Input = $it; Type = if ($isIp) { 'Reverse' } else { 'Forward' }
            Resolved = if ($isIp) { $name } else { $addrs }
            MAC = if ($wantMac -and $isIp) { $neigh[$it] } else { $null }
            Error = $err
        })
    }
    Ok $rows
}

# ---------------------------------------------------------------- tool: DNS records
function Tool-Dns ($q) {
    $names = @(($q.names -split '[,\s]+') | Where-Object { $_ })
    if (-not $names) { return Err "No names" 400 }
    $type = if ($q.type) { $q.type } else { 'A' }
    $server = $q.server
    $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($n in $names) {
        try {
            $p = @{ Name = $n; Type = $type; ErrorAction = 'Stop' }
            if ($server) { $p.Server = $server; $p.DnsOnly = $true }
            foreach ($r in Resolve-DnsName @p) {
                $text = if ($r.Strings) { $r.Strings -join ' ' } else { $null }
                $val = $r.IPAddress ?? $r.NameHost ?? $r.NameExchange ?? $r.NameTarget ?? $text ?? $r.PrimaryServer
                $rows.Add([pscustomobject]@{
                    Name = $r.Name; Type = "$($r.Type)"; TTL = $r.TTL
                    Value = "$val"; Section = "$($r.Section)"
                })
            }
        } catch {
            $rows.Add([pscustomobject]@{ Name = $n; Type = $type; TTL = $null; Value = "ERROR: $($_.Exception.Message)"; Section = '' })
        }
    }
    Ok $rows
}

# ---------------------------------------------------------------- tool: route
function Tool-Route {
    $rows = foreach ($r in Get-NetRoute -ErrorAction SilentlyContinue) {
        $alias = $r.InterfaceAlias
        [pscustomobject]@{
            Destination = $r.DestinationPrefix; NextHop = $r.NextHop
            Metric = $r.RouteMetric; IfMetric = $r.InterfaceMetric
            Interface = $alias; IfIndex = $r.ifIndex
            Protocol = "$($r.Protocol)"; Type = "$($r.AddressFamily)"
            Store = "$($r.Store)"
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: adapters / InfoNet
function Tool-Adapters {
    $stats = @{}; foreach ($s in Get-NetAdapterStatistics -ErrorAction SilentlyContinue) { $stats[$s.Name] = $s }
    $dns   = @{}; foreach ($d in Get-DnsClientServerAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue) { $dns[$d.InterfaceIndex] = ($d.ServerAddresses -join ', ') }
    $rows = foreach ($a in Get-NetAdapter -ErrorAction SilentlyContinue) {
        $ips = (Get-NetIPAddress -InterfaceIndex $a.ifIndex -ErrorAction SilentlyContinue | Where-Object { $_.AddressFamily -eq 'IPv4' } | Select-Object -Expand IPAddress) -join ', '
        $gw  = (Get-NetRoute -InterfaceIndex $a.ifIndex -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue | Select-Object -First 1).NextHop
        $st  = $stats[$a.Name]
        [pscustomobject]@{
            Name = $a.Name; Description = $a.InterfaceDescription; Status = "$($a.Status)"
            MAC = $a.MacAddress; LinkSpeed = $a.LinkSpeed
            IPv4 = $ips; Gateway = $gw; DNS = $dns[$a.ifIndex]
            MTU = (Get-NetIPInterface -InterfaceIndex $a.ifIndex -AddressFamily IPv4 -ErrorAction SilentlyContinue | Select-Object -First 1).NlMtu
            RxBytes = if ($st) { [int64]$st.ReceivedBytes } else { $null }
            TxBytes = if ($st) { [int64]$st.SentBytes } else { $null }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: wifi
function Tool-Wifi ($q) {
    if (-not $script:NativeOk) { return Err "Native helper unavailable" 500 }
    $scan = ($q.scan -eq 'true')
    $res = [Veagle.Wlan]::GetBss($scan)
    if ($res.Items.Count -eq 0 -and $res.Error) { return Err "WLAN: $($res.Error)" 500 }
    Ok @{ items = @($res.Items); interfaces = $res.Interfaces; error = $res.Error }
}

# ---------------------------------------------------------------- tool: LAN scan
function Tool-Lan {
    $local = Get-NetIPAddress -AddressFamily IPv4 -ErrorAction SilentlyContinue |
        Where-Object { $_.PrefixLength -ge 23 -and $_.IPAddress -notlike '169.254.*' -and $_.IPAddress -ne '127.0.0.1' } |
        Select-Object -First 1
    if (-not $local) { return Err "No suitable IPv4 subnet found" 400 }
    $parts = $local.IPAddress.Split('.')
    $base  = "$($parts[0]).$($parts[1]).$($parts[2])"

    # Populate ARP cache with a quick parallel sweep of the /24.
    1..254 | ForEach-Object -Parallel {
        $ip = "$using:base.$_"
        [void](Test-Connection -TargetName $ip -Count 1 -TimeoutSeconds 1 -Quiet -ErrorAction SilentlyContinue)
    } -ThrottleLimit 64

    $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($n in Get-NetNeighbor -AddressFamily IPv4 -ErrorAction SilentlyContinue) {
        if ("$($n.IPAddress)" -notlike "$base.*") { continue }
        if ($n.State -in 'Unreachable','Incomplete') { continue }
        if ($n.LinkLayerAddress -in '','00-00-00-00-00-00','FF-FF-FF-FF-FF-FF') { continue }
        $hostName = $null
        try { $hostName = (Resolve-DnsName -Name "$($n.IPAddress)" -Type PTR -QuickTimeout -ErrorAction Stop | Select-Object -First 1).NameHost } catch {}
        $rows.Add([pscustomobject]@{
            IPAddress = "$($n.IPAddress)"; MAC = "$($n.LinkLayerAddress)"
            Vendor = (Get-OuiVendor "$($n.LinkLayerAddress)"); Host = $hostName; State = "$($n.State)"
        })
    }
    Ok ($rows | Sort-Object { [version](($_.IPAddress)) } )
}

$script:Oui = $null
function Get-OuiVendor ($mac) {
    if (-not $mac) { return $null }
    if ($null -eq $script:Oui) {
        $script:Oui = @{}
        $f = Join-Path $root 'data\oui.txt'
        if (Test-Path $f) {
            foreach ($line in Get-Content $f) {
                $kv = $line -split '\t', 2
                if ($kv.Count -eq 2) { $script:Oui[$kv[0].ToUpper()] = $kv[1] }
            }
        }
    }
    $pfx = ($mac -replace '[:-]', '').Substring(0, [math]::Min(6, ($mac -replace '[:-]','').Length)).ToUpper()
    $script:Oui[$pfx]
}

# ---------------------------------------------------------------- tool: shares
function Tool-Shares ($q) {
    if (-not $script:NativeOk) { return Err "Native helper unavailable" 500 }
    $res = [Veagle.NetShares]::Shares([string]$q.server)
    if ($res.Code -ne 0) { return Err "NetShareEnum error $($res.Code)" 500 }
    Ok @($res.Items)
}

# ---------------------------------------------------------------- tool: whois / ipinfo (RDAP)
function Tool-Whois ($q) {
    $target = "$($q.q)".Trim()
    if (-not $target) { return Err "No query" 400 }
    $isIp = [System.Net.IPAddress]::TryParse($target, [ref]([System.Net.IPAddress]$null))
    $url  = if ($isIp) { "https://rdap.org/ip/$target" } else { "https://rdap.org/domain/$target" }
    try {
        $r = Invoke-RestMethod -Uri $url -TimeoutSec 15 -Headers @{ 'User-Agent' = 'Veagle/1.0' } -ErrorAction Stop
        $entities = @()
        foreach ($e in $r.entities) {
            $name = $null
            if ($e.vcardArray) { foreach ($v in $e.vcardArray[1]) { if ($v[0] -eq 'fn') { $name = $v[3] } } }
            $entities += [pscustomobject]@{ Roles = ($e.roles -join ', '); Handle = $e.handle; Name = $name }
        }
        Ok @{
            type = if ($isIp) { 'ip' } else { 'domain' }
            handle = $r.handle; name = $r.name ?? $r.ldhName
            startAddress = $r.startAddress; endAddress = $r.endAddress; country = $r.country
            status = ($r.status -join ', ')
            events = @($r.events | ForEach-Object { [pscustomobject]@{ action = $_.eventAction; date = $_.eventDate } })
            entities = $entities
            nameservers = @($r.nameservers | ForEach-Object { $_.ldhName })
            raw = ($r | ConvertTo-Json -Depth 6 -Compress)
        }
    } catch { Err "RDAP lookup failed: $($_.Exception.Message)" }
}

# ---------------------------------------------------------------- tool: latency
function Tool-Latency {
    $procs = Get-ProcessMap
    $seen = @{}
    $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($c in Get-NetTCPConnection -State Established -ErrorAction SilentlyContinue) {
        $ra = "$($c.RemoteAddress)"
        if ($ra -in '127.0.0.1','::1','0.0.0.0' -or $seen.ContainsKey($ra)) { continue }
        $seen[$ra] = $true
        $lat = $null
        try { $t = Test-Connection -TargetName $ra -Count 1 -TimeoutSeconds 2 -ErrorAction Stop; if ("$($t.Status)" -eq 'Success') { $lat = [double]$t.Latency } } catch {}
        $p = $procs[[int]$c.OwningProcess]
        $rows.Add([pscustomobject]@{
            RemoteAddress = $ra; RemotePort = $c.RemotePort; LatencyMs = $lat
            Process = $p.Name; PID = [int]$c.OwningProcess
        })
    }
    Ok $rows
}

# ---------------------------------------------------------------- tool: host summary
function Tool-SysInfo {
    $os = Get-CimInstance Win32_OperatingSystem -ErrorAction SilentlyContinue
    Ok @{
        Host = [System.Net.Dns]::GetHostName()
        OS = $os.Caption; Version = $os.Version; Build = $os.BuildNumber
        User = "$env:USERDOMAIN\$env:USERNAME"; Admin = $script:IsAdmin
        NativeHelpers = $script:NativeOk; PowerShell = $PSVersionTable.PSVersion.ToString()
        Uptime = if ($os) { ((Get-Date) - $os.LastBootUpTime).ToString('d\.hh\:mm\:ss') } else { $null }
    }
}

# ---------------------------------------------------------------- tool: processes
function Tool-Process {
    $rows = foreach ($p in Get-CimInstance Win32_Process -ErrorAction SilentlyContinue) {
        [pscustomobject]@{
            Name = $p.Name; PID = [int]$p.ProcessId; PPID = [int]$p.ParentProcessId
            Threads = [int]$p.ThreadCount; Handles = [int]$p.HandleCount
            WorkingSet = [int64]$p.WorkingSetSize; Path = $p.ExecutablePath
            CommandLine = $p.CommandLine
            Created = if ($p.CreationDate) { $p.CreationDate.ToString('yyyy-MM-dd HH:mm:ss') } else { $null }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: services
function Tool-Services {
    $rows = foreach ($s in Get-CimInstance Win32_Service -ErrorAction SilentlyContinue) {
        [pscustomobject]@{
            Name = $s.Name; DisplayName = $s.DisplayName; State = $s.State; StartMode = $s.StartMode
            Account = $s.StartName; PID = [int]$s.ProcessId; Path = $s.PathName; Description = $s.Description
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: startup
function Tool-Startup {
    $rows = foreach ($s in Get-CimInstance Win32_StartupCommand -ErrorAction SilentlyContinue) {
        [pscustomobject]@{ Name = $s.Name; Command = $s.Command; Location = $s.Location; User = $s.User }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: scheduled tasks
function Tool-Tasks {
    $rows = foreach ($t in Get-ScheduledTask -ErrorAction SilentlyContinue) {
        [pscustomobject]@{
            Name = $t.TaskName; Path = $t.TaskPath; State = "$($t.State)"
            Enabled = [bool]$t.Settings.Enabled; Author = $t.Author
            Action = ($t.Actions.Execute | Where-Object { $_ }) -join '; '
            Description = $t.Description
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: drivers
function Tool-Drivers {
    $rows = foreach ($d in Get-CimInstance Win32_SystemDriver -ErrorAction SilentlyContinue) {
        [pscustomobject]@{
            Name = $d.Name; DisplayName = $d.DisplayName; State = $d.State
            StartMode = $d.StartMode; Type = $d.ServiceType; Path = $d.PathName
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: USB devices
function Tool-Usb {
    $rows = foreach ($d in Get-PnpDevice -PresentOnly -ErrorAction SilentlyContinue | Where-Object { $_.InstanceId -like 'USB*' -or $_.Class -eq 'USB' }) {
        [pscustomobject]@{
            Name = $d.FriendlyName; Status = "$($d.Status)"; Class = $d.Class
            Manufacturer = $d.Manufacturer; InstanceId = $d.InstanceId
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: installed programs
# Τα προγράμματα γράφουν την ημερομηνία με διάφορους τρόπους. Όλα γίνονται ηη/μμ/εεεε.
function Format-InstallDate ($v) {
    $t = "$v".Trim()
    if (-not $t) { return $null }
    $y = 0; $m = 0; $d = 0
    if ($t -match '^(\d{4})(\d{2})(\d{2})$' -or $t -match '^(\d{4})[-/.](\d{1,2})[-/.](\d{1,2})(?:[ T].*)?$') { $y = [int]$Matches[1]; $m = [int]$Matches[2]; $d = [int]$Matches[3] }
    elseif ($t -match '^(\d{1,2})([-/.])(\d{1,2})[-/.](\d{4})(?: .*)?$') {
        $a = [int]$Matches[1]; $sep = $Matches[2]; $b = [int]$Matches[3]; $y = [int]$Matches[4]
        # με τελεία είναι ημέρα.μήνας, με κάθετο ο αμερικάνικος τρόπος (μήνας/ημέρα), εκτός αν δεν βγαίνει
        if ($a -gt 12 -or ($sep -eq '.' -and $b -le 12)) { $d = $a; $m = $b } else { $m = $a; $d = $b }
    }
    if ($y -lt 1980 -or $y -gt 2200 -or $m -lt 1 -or $m -gt 12 -or $d -lt 1 -or $d -gt [datetime]::DaysInMonth($y, $m)) { return $t }
    '{0:00}/{1:00}/{2}' -f $d, $m, $y
}
function Tool-Installed {
    $keys = @(
        'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*',
        'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*'
    )
    $seen = @{}; $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($k in $keys) {
        foreach ($p in Get-ItemProperty $k -ErrorAction SilentlyContinue) {
            if (-not $p.DisplayName -or $p.SystemComponent -eq 1) { continue }
            $id = "$($p.DisplayName)|$($p.DisplayVersion)"
            if ($seen.ContainsKey($id)) { continue }; $seen[$id] = $true
            $rows.Add([pscustomobject]@{
                DisplayName = $p.DisplayName; DisplayVersion = $p.DisplayVersion; Publisher = $p.Publisher
                InstallDate = Format-InstallDate $p.InstallDate
                EstimatedSize = if ($p.EstimatedSize) { [int64]$p.EstimatedSize * 1024 } else { $null }
                InstallLocation = $p.InstallLocation; UninstallString = $p.UninstallString
            })
        }
    }
    Ok ($rows | Sort-Object DisplayName)
}

# ---------------------------------------------------------------- tool: event log
function Tool-Events ($q) {
    $log = if ($q.log) { $q.log } else { 'System' }
    $max = [int]($q.max ?? 200); if ($max -lt 1) { $max = 1 } elseif ($max -gt 2000) { $max = 2000 }
    $filter = @{ LogName = $log }
    $hours = [int]($q.hours ?? 0); if ($hours -gt 0) { $filter.StartTime = (Get-Date).AddHours(-$hours) }
    $lvl = @{ Critical = 1; Error = 2; Warning = 3; Information = 4 }
    if ($q.level -and $q.level -ne 'All' -and $lvl.ContainsKey($q.level)) { $filter.Level = $lvl[$q.level] }
    try { $ev = Get-WinEvent -FilterHashtable $filter -MaxEvents $max -ErrorAction Stop }
    catch { return Err "Event log '$log': $($_.Exception.Message)" }
    $rows = foreach ($e in $ev) {
        [pscustomobject]@{
            TimeCreated = $e.TimeCreated.ToString('yyyy-MM-dd HH:mm:ss')
            Level = "$($e.LevelDisplayName)"; LevelNum = [int]$e.Level; Id = [int]$e.Id; Provider = $e.ProviderName
            Message = if ($e.Message) { ($e.Message -replace '\s+', ' ').Trim() } else { '' }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: drives / volumes
function Tool-Drives {
    $rows = foreach ($v in Get-Volume -ErrorAction SilentlyContinue) {
        [pscustomobject]@{
            Drive = $v.DriveLetter; Label = $v.FileSystemLabel; FS = $v.FileSystem; Type = "$($v.DriveType)"
            Health = "$($v.HealthStatus)"; Size = [int64]$v.Size; Free = [int64]$v.SizeRemaining
            UsedPct = if ($v.Size) { [math]::Round(100 - ($v.SizeRemaining / $v.Size * 100), 1) } else { $null }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: sniffer
function Tool-Sniff ($seg, $q, $body) {
    if (-not $script:NativeOk) { return Err "Native helper unavailable" 500 }
    switch ($seg) {
        'start'  { Ok ([Veagle.Sniffer]::Start()) }
        'stop'   { Ok ([Veagle.Sniffer]::Stop()) }
        'clear'  { [Veagle.Sniffer]::Clear(); Ok ([Veagle.Sniffer]::Status()) }
        'status' { Ok ([Veagle.Sniffer]::Status()) }
        'conversations' { Ok @([Veagle.Sniffer]::Conversations()) }
        'stats'  { Ok @([Veagle.Sniffer]::Stats()) }
        'dns'    { Ok @([Veagle.Sniffer]::Dns(0)) }
        'http'   { Ok @([Veagle.Sniffer]::Http()) }
        'data'   { Ok @([Veagle.Sniffer]::ConversationData([int64]$q.id)) }
        default  { Err "Unknown sniffer action" 404 }
    }
}

# ---------------------------------------------------------------- helpers for event logs
# Returns @() when there is simply nothing to show; real failures are reported.
function Get-Ev ($filter, $max) {
    try { @(Get-WinEvent -FilterHashtable $filter -MaxEvents $max -ErrorAction Stop) }
    catch {
        if ($_.FullyQualifiedErrorId -match '^(NoMatchingEventsFound|NoMatchingProvidersFound)') { @() } else { throw }
    }
}
function Get-EvData ($e) {
    $h = @{}
    foreach ($d in ([xml]$e.ToXml()).Event.EventData.Data) { if ($d.Name) { $h[$d.Name] = "$($d.'#text')" } }
    $h
}
function Get-Since ($q, $default) {
    $days = [int]($q.days ?? $default); if ($days -lt 1) { $days = 1 } elseif ($days -gt 365) { $days = 365 }
    (Get-Date).AddDays(-$days)
}
function Format-When ($d) { if ($d) { $d.ToString('yyyy-MM-dd HH:mm:ss') } else { $null } }
function Shorten ($t) { if ($t) { ($t -replace '\s+', ' ').Trim() } else { '' } }

# ---------------------------------------------------------------- tool: blue screens
$script:BugNames = @{
    0x0A = 'IRQL_NOT_LESS_OR_EQUAL'; 0x1A = 'MEMORY_MANAGEMENT'; 0x1E = 'KMODE_EXCEPTION_NOT_HANDLED'
    0x24 = 'NTFS_FILE_SYSTEM'; 0x3B = 'SYSTEM_SERVICE_EXCEPTION'; 0x50 = 'PAGE_FAULT_IN_NONPAGED_AREA'
    0x7A = 'KERNEL_DATA_INPAGE_ERROR'; 0x7B = 'INACCESSIBLE_BOOT_DEVICE'; 0x7E = 'SYSTEM_THREAD_EXCEPTION_NOT_HANDLED'
    0x7F = 'UNEXPECTED_KERNEL_MODE_TRAP'; 0x9F = 'DRIVER_POWER_STATE_FAILURE'; 0xC2 = 'BAD_POOL_CALLER'
    0xD1 = 'DRIVER_IRQL_NOT_LESS_OR_EQUAL'; 0xEF = 'CRITICAL_PROCESS_DIED'; 0xF4 = 'CRITICAL_OBJECT_TERMINATION'
    0x101 = 'CLOCK_WATCHDOG_TIMEOUT'; 0x116 = 'VIDEO_TDR_FAILURE'; 0x124 = 'WHEA_UNCORRECTABLE_ERROR'
    0x133 = 'DPC_WATCHDOG_VIOLATION'; 0x139 = 'KERNEL_SECURITY_CHECK_FAILURE'; 0x154 = 'UNEXPECTED_STORE_EXCEPTION'
}
function Format-Bug ([long]$code) {
    $name = if ($code -le [int]::MaxValue) { $script:BugNames[[int]$code] } else { $null }
    @{ Code = ('0x{0:X}' -f $code); Name = $name }
}
function Tool-BlueScreen ($q) {
    $since = Get-Since $q 90
    $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($e in Get-Ev @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-WER-SystemErrorReporting'; Id = 1001; StartTime = $since } 200) {
        $raw = "$($e.Properties[0].Value)"
        $b = if ($raw -match '^\s*0x([0-9a-fA-F]+)') { Format-Bug ([Convert]::ToInt64($Matches[1], 16)) } else { @{ Code = $raw; Name = $null } }
        $rows.Add([pscustomobject]@{ Time = (Format-When $e.TimeCreated); Kind = 'Μπλε οθόνη'; Code = $b.Code; Name = $b.Name
            Info = if ($e.Properties.Count -gt 1) { "$($e.Properties[1].Value)" } else { $raw } })
    }
    foreach ($e in Get-Ev @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-Kernel-Power'; Id = 41; StartTime = $since } 200) {
        $d = Get-EvData $e
        $n = [long]($d['BugcheckCode'] ?? 0)
        if ($n) { $b = Format-Bug $n; $kind = 'Επανεκκίνηση μετά από σφάλμα' } else { $b = @{ Code = ''; Name = $null }; $kind = 'Απότομο σβήσιμο (π.χ. διακοπή ρεύματος ή κόλλημα)' }
        $rows.Add([pscustomobject]@{ Time = (Format-When $e.TimeCreated); Kind = $kind; Code = $b.Code; Name = $b.Name; Info = 'Kernel-Power 41' })
    }
    Ok @($rows | Sort-Object Time -Descending)
}

# ---------------------------------------------------------------- tool: application crashes
function Tool-Crashes ($q) {
    $since = Get-Since $q 30
    $rows = foreach ($e in Get-Ev @{ LogName = 'Application'; ProviderName = 'Application Error', 'Application Hang'; Id = 1000, 1002; StartTime = $since } 500) {
        $p = $e.Properties
        $crash = $e.Id -eq 1000
        $pathAt = if ($crash) { 10 } else { 5 }
        [pscustomobject]@{
            Time = (Format-When $e.TimeCreated)
            Kind = if ($crash) { 'Έκλεισε απότομα' } else { 'Κόλλησε' }
            App = if ($p.Count -gt 0) { "$($p[0].Value)" } else { '' }
            Version = if ($p.Count -gt 1) { "$($p[1].Value)" } else { '' }
            Module = if ($crash -and $p.Count -gt 3) { "$($p[3].Value)" } else { '' }
            Code = if ($crash -and $p.Count -gt 6) { "0x$($p[6].Value)" -replace '^0x0x', '0x' } else { '' }
            Path = if ($p.Count -gt $pathAt) { "$($p[$pathAt].Value)" } else { '' }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: power on / off times
function Tool-OnTimes ($q) {
    $since = Get-Since $q 30
    $rows = [System.Collections.Generic.List[object]]::new()
    function Add-Row ($e, $what, $detail) { $rows.Add([pscustomobject]@{ Time = (Format-When $e.TimeCreated); Event = $what; Detail = $detail }) }
    foreach ($e in Get-Ev @{ LogName = 'System'; ProviderName = 'EventLog'; Id = 6005, 6006, 6008; StartTime = $since } 600) {
        switch ($e.Id) {
            6005 { Add-Row $e 'Άνοιξε' '' }
            6006 { Add-Row $e 'Έκλεισε κανονικά' '' }
            6008 { Add-Row $e 'Το προηγούμενο κλείσιμο ήταν απότομο' (Shorten $e.Message) }
        }
    }
    foreach ($e in Get-Ev @{ LogName = 'System'; ProviderName = 'User32'; Id = 1074; StartTime = $since } 300) {
        $p = $e.Properties
        Add-Row $e 'Ζητήθηκε κλείσιμο ή επανεκκίνηση' $(if ($p.Count -gt 6) { "$($p[4].Value) · $($p[0].Value) · $($p[6].Value)" } else { Shorten $e.Message })
    }
    foreach ($e in Get-Ev @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-Kernel-Power'; Id = 42; StartTime = $since } 300) { Add-Row $e 'Μπήκε σε αναστολή' '' }
    foreach ($e in Get-Ev @{ LogName = 'System'; ProviderName = 'Microsoft-Windows-Power-Troubleshooter'; Id = 1; StartTime = $since } 300) { Add-Row $e 'Ξύπνησε από αναστολή' '' }
    Ok @($rows | Sort-Object Time -Descending)
}

# ---------------------------------------------------------------- tool: Windows Update history
function Tool-Updates ($q) {
    $max = [int]($q.max ?? 100); if ($max -lt 1) { $max = 1 } elseif ($max -gt 500) { $max = 500 }
    $searcher = (New-Object -ComObject Microsoft.Update.Session).CreateUpdateSearcher()
    $total = $searcher.GetTotalHistoryCount()
    if ($total -lt 1) { return Ok @() }
    $results = @{ 0 = 'Δεν ξεκίνησε'; 1 = 'Σε εξέλιξη'; 2 = 'Επιτυχία'; 3 = 'Επιτυχία με σφάλματα'; 4 = 'Απέτυχε'; 5 = 'Ακυρώθηκε' }
    $rows = foreach ($h in $searcher.QueryHistory(0, [math]::Min($total, $max))) {
        if (-not $h.Title) { continue }
        [pscustomobject]@{
            Date = (Format-When ([datetime]::SpecifyKind($h.Date, 'Utc').ToLocalTime()))
            Result = $results[[int]$h.ResultCode]
            Operation = if ([int]$h.Operation -eq 2) { 'Απεγκατάσταση' } else { 'Εγκατάσταση' }
            KB = if ($h.Title -match '(KB\d+)') { $Matches[1] } else { '' }
            Title = $h.Title
            Error = if ([int]$h.ResultCode -ge 3 -and $h.HResult) { '0x{0:X8}' -f [int]$h.HResult } else { '' }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: boot performance
function Tool-Boot ($q) {
    if (-not $script:IsAdmin) { return Err 'Θέλει διαχειριστή: κλείσε το μαύρο παράθυρο και άνοιξε το VEAGLE-Admin.bat.' 403 }
    $since = Get-Since $q 90
    $kinds = @{ 100 = 'Εκκίνηση'; 101 = 'Αργό πρόγραμμα'; 102 = 'Αργός οδηγός'; 103 = 'Αργή υπηρεσία' }
    $rows = foreach ($e in Get-Ev @{ LogName = 'Microsoft-Windows-Diagnostics-Performance/Operational'; Id = @(100..110); StartTime = $since } 300) {
        $d = Get-EvData $e
        $total = if ($e.Id -eq 100) { $d['BootTime'] } else { $d['TotalTime'] }
        $slow  = if ($e.Id -eq 100) { $d['BootPostBootTime'] } else { $d['DegradationTime'] }
        [pscustomobject]@{
            Time = (Format-When $e.TimeCreated)
            Kind = $kinds[[int]$e.Id] ?? 'Άλλη καθυστέρηση'
            Name = if ($e.Id -eq 100) { 'Windows' } else { $d['FriendlyName'] ? $d['FriendlyName'] : $d['Name'] }
            Seconds = if ($total) { [math]::Round([double]$total / 1000, 1) } else { $null }
            ExtraSeconds = if ($slow) { [math]::Round([double]$slow / 1000, 1) } else { $null }
            Id = [int]$e.Id
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: Wi-Fi history
function Tool-WifiHistory ($q) {
    $since = Get-Since $q 30
    $kinds = @{ 8001 = 'Συνδέθηκε'; 8002 = 'Απέτυχε η σύνδεση'; 8003 = 'Αποσυνδέθηκε' }
    $rows = foreach ($e in Get-Ev @{ LogName = 'Microsoft-Windows-WLAN-AutoConfig/Operational'; Id = 8001, 8002, 8003; StartTime = $since } 1000) {
        $d = Get-EvData $e
        [pscustomobject]@{
            Time = (Format-When $e.TimeCreated); Event = $kinds[[int]$e.Id]
            SSID = $d['SSID']; Adapter = $d['InterfaceDescription']
            Reason = $d['FailureReason'] ? $d['FailureReason'] : $d['Reason']
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: disk health
function Tool-DiskHealth {
    $rows = foreach ($d in Get-PhysicalDisk -ErrorAction Stop) {
        $c = $null
        try { $c = $d | Get-StorageReliabilityCounter -ErrorAction Stop } catch {}
        [pscustomobject]@{
            Name = $d.FriendlyName; Media = "$($d.MediaType)"; Bus = "$($d.BusType)"; Size = [int64]$d.Size
            Health = "$($d.HealthStatus)"; Status = "$($d.OperationalStatus)"
            TempC = if ($c -and $c.Temperature) { [int]$c.Temperature } else { $null }
            WearPct = if ($c -and $null -ne $c.Wear) { [int]$c.Wear } else { $null }
            PowerOnHours = if ($c -and $c.PowerOnHours) { [int64]$c.PowerOnHours } else { $null }
            ReadErrors = if ($c -and $null -ne $c.ReadErrorsUncorrected) { [int64]$c.ReadErrorsUncorrected } else { $null }
            Note = if ($c) { '' } elseif ($script:IsAdmin) { 'Ο δίσκος δεν δίνει αναλυτικά στοιχεία' } else { 'Για θερμοκρασία και φθορά άνοιξε το VEAGLE-Admin.bat' }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: folder sizes
function Get-InputPath ($q, $default) {
    $p = "$($q.path)".Trim().Trim('"').Trim()
    if (-not $p) { $p = $default }
    $p
}
function Tool-Folders ($q) {
    $path = Get-InputPath $q ([Environment]::GetFolderPath('UserProfile'))
    if ($path -match '^[\\/]{2}') { return Err 'Δίνεις μόνο φάκελο αυτού του υπολογιστή (όχι διαδρομή δικτύου).' 400 }
    if ($path -match '^[A-Za-z]:$') { $path += '\' }
    if (-not (Test-Path -LiteralPath $path -PathType Container)) { return Err "Δεν βρέθηκε ο φάκελος: $path" 400 }
    $opt = [System.IO.EnumerationOptions]::new()
    $opt.IgnoreInaccessible = $true
    $opt.AttributesToSkip = [System.IO.FileAttributes]::ReparsePoint   # no junction loops
    $top = [System.IO.DirectoryInfo]::new((Get-Item -LiteralPath $path -Force).FullName)
    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    $limit = 60
    $rows = [System.Collections.Generic.List[object]]::new()
    $size = [int64]0; $count = 0
    foreach ($f in $top.EnumerateFiles('*', $opt)) { $size += $f.Length; $count++ }
    $rows.Add([pscustomobject]@{ Folder = '(αρχεία απευθείας εδώ)'; Size = $size; Files = $count; Note = ''; Path = $top.FullName })
    $opt.RecurseSubdirectories = $false
    $subs = @($top.EnumerateDirectories('*', $opt))
    $opt.RecurseSubdirectories = $true
    foreach ($sub in $subs) {
        $size = [int64]0; $count = 0; $note = ''
        if ($clock.Elapsed.TotalSeconds -ge $limit) { $note = 'Δεν μετρήθηκε (όριο χρόνου)'; $size = $null; $count = $null }
        else {
            try {
                foreach ($f in $sub.EnumerateFiles('*', $opt)) {
                    $size += $f.Length; $count++
                    if ($clock.Elapsed.TotalSeconds -ge $limit) { $note = 'Μερικό (όριο χρόνου)'; break }
                }
            } catch { $note = 'Μερικό (δεν διαβάζεται όλος)' }
        }
        $rows.Add([pscustomobject]@{ Folder = $sub.Name; Size = $size; Files = $count; Note = $note; Path = $sub.FullName })
    }
    Ok @($rows | Sort-Object Size -Descending)
}

# ---------------------------------------------------------------- tool: file hashes
function Tool-Hash ($q) {
    $path = Get-InputPath $q ''
    if (-not $path) { return Err 'Γράψε τη διαδρομή ενός αρχείου ή φακέλου.' 400 }
    if ($path -match '^[\\/]{2}') { return Err 'Δίνεις μόνο αρχείο αυτού του υπολογιστή (όχι διαδρομή δικτύου).' 400 }
    if (-not (Test-Path -LiteralPath $path)) { return Err "Δεν βρέθηκε: $path" 400 }
    $item = Get-Item -LiteralPath $path -Force
    $files = if ($item.PSIsContainer) { @(Get-ChildItem -LiteralPath $item.FullName -File -Force -ErrorAction SilentlyContinue | Select-Object -First 50) } else { @($item) }
    $want = ("$($q.expect)" -replace '\s', '').ToUpper()
    $rows = foreach ($f in $files) {
        $h = @{}; $note = ''
        if ($item.PSIsContainer -and $f.Length -gt 500MB) { $note = 'Πολύ μεγάλο: δώσε το μόνο του' }
        else {
            try { foreach ($a in 'SHA256', 'SHA1', 'MD5') { $h[$a] = (Get-FileHash -LiteralPath $f.FullName -Algorithm $a -ErrorAction Stop).Hash } }
            catch { $note = 'Δεν διαβάζεται' }
        }
        [pscustomobject]@{
            File = $f.Name; Size = [int64]$f.Length
            Match = if (-not $want -or $note) { '' } elseif ($want -in $h.Values) { 'ΙΔΙΟ' } else { 'ΔΙΑΦΟΡΕΤΙΚΟ' }
            SHA256 = $h['SHA256']; SHA1 = $h['SHA1']; MD5 = $h['MD5']; Note = $note; Path = $f.FullName
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: battery
function Tool-Battery {
    $live = @(Get-CimInstance Win32_Battery -ErrorAction SilentlyContinue)
    if (-not $live.Count) { return Ok @() }
    $tmp = Join-Path ([System.IO.Path]::GetTempPath()) "veagle-battery-$([guid]::NewGuid().ToString('N')).xml"
    $batteries = @()
    try {
        $null = & powercfg.exe /batteryreport /xml /output $tmp 2>&1
        if (Test-Path -LiteralPath $tmp) { $batteries = @(([xml](Get-Content -LiteralPath $tmp -Raw)).BatteryReport.Batteries.Battery | Where-Object { $_ }) }
    } catch {} finally { Remove-Item -LiteralPath $tmp -Force -ErrorAction SilentlyContinue }
    $n = [math]::Max($batteries.Count, $live.Count)
    $rows = for ($i = 0; $i -lt $n; $i++) {
        $b = if ($i -lt $batteries.Count) { $batteries[$i] } else { $null }
        $l = if ($i -lt $live.Count) { $live[$i] } else { $null }
        $design = [int64]("$($b.DesignCapacity)" -as [int64]); $full = [int64]("$($b.FullChargeCapacity)" -as [int64])
        [pscustomobject]@{
            Name = ($b.Id ?? $l.Name); Maker = $b.Manufacturer
            ChargePct = $l.EstimatedChargeRemaining
            DesignmWh = if ($design) { $design } else { $null }
            FullmWh = if ($full) { $full } else { $null }
            WearPct = if ($design -and $full) { [math]::Max(0, [math]::Round(100 - $full / $design * 100, 1)) } else { $null }
            Cycles = if ("$($b.CycleCount)" -as [int]) { [int]$b.CycleCount } else { $null }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: monitors
function ConvertFrom-CharCodes ($a) { if ($a) { -join ($a | Where-Object { $_ } | ForEach-Object { [char]$_ }) } else { '' } }
function Tool-Monitors {
    $size = @{}
    foreach ($s in Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorBasicDisplayParams -ErrorAction SilentlyContinue) { $size[$s.InstanceName] = $s }
    try { $ids = @(Get-CimInstance -Namespace root\wmi -ClassName WmiMonitorID -ErrorAction Stop) }
    catch { return Err "Τα Windows δεν δίνουν στοιχεία οθόνης εδώ (συχνό σε εικονικές μηχανές). $($_.Exception.Message)" }
    $rows = foreach ($m in $ids) {
        $s = $size[$m.InstanceName]
        $inch = if ($s -and $s.MaxHorizontalImageSize -and $s.MaxVerticalImageSize) {
            [math]::Round([math]::Sqrt([math]::Pow($s.MaxHorizontalImageSize, 2) + [math]::Pow($s.MaxVerticalImageSize, 2)) / 2.54, 1) } else { $null }
        [pscustomobject]@{
            Model = (ConvertFrom-CharCodes $m.UserFriendlyName); Maker = (ConvertFrom-CharCodes $m.ManufacturerName)
            Year = [int]$m.YearOfManufacture; Week = [int]$m.WeekOfManufacture; Inches = $inch
            Serial = (ConvertFrom-CharCodes $m.SerialNumberID); Active = [bool]$m.Active
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: security overview
function Tool-Security {
    $rows = [System.Collections.Generic.List[object]]::new()
    function Add-Row ($cat, $name, $state, $detail) { $rows.Add([pscustomobject]@{ Category = $cat; Name = $name; State = $state; Detail = $detail }) }
    foreach ($pair in @(@('AntiVirusProduct', 'Antivirus'), @('FirewallProduct', 'Firewall άλλης εταιρείας'))) {
        try {
            foreach ($p in Get-CimInstance -Namespace root/SecurityCenter2 -ClassName $pair[0] -ErrorAction Stop) {
                $hex = '{0:X6}' -f [int]$p.productState
                $on = $hex.Substring(2, 2) -in '10', '11'
                $detail = if ($pair[0] -eq 'AntiVirusProduct') { if ($hex.Substring(4, 2) -eq '00') { 'Ορισμοί ενημερωμένοι' } else { 'Οι ορισμοί φαίνονται παλιοί' } } else { '' }
                Add-Row $pair[1] $p.displayName $(if ($on) { 'Ενεργό' } else { 'Ανενεργό' }) $detail
            }
        } catch { Add-Row $pair[1] 'Κέντρο ασφαλείας' 'Άγνωστο' 'Δεν διαβάζεται σε αυτό το σύστημα' }
    }
    try {
        foreach ($f in Get-NetFirewallProfile -ErrorAction Stop) {
            Add-Row 'Τείχος προστασίας Windows' "$($f.Name)" $(if ("$($f.Enabled)" -eq 'True') { 'Ενεργό' } else { 'Ανενεργό' }) ''
        }
    } catch { Add-Row 'Τείχος προστασίας Windows' '' 'Άγνωστο' $_.Exception.Message }
    try {
        $s = Get-MpComputerStatus -ErrorAction Stop
        Add-Row 'Microsoft Defender' 'Προστασία σε πραγματικό χρόνο' $(if ($s.RealTimeProtectionEnabled) { 'Ενεργό' } else { 'Ανενεργό' }) 'Είναι φυσιολογικό να είναι ανενεργό όταν έχεις άλλο antivirus'
        $upd = $s.AntivirusSignatureLastUpdated
        if ($upd -and $upd.Year -gt 1970) { Add-Row 'Microsoft Defender' 'Τελευταία ενημέρωση ορισμών' (Format-When $upd) 'Πότε πήρε ο Defender τους τελευταίους ορισμούς ιών' }
        else { Add-Row 'Microsoft Defender' 'Τελευταία ενημέρωση ορισμών' '—' 'Τα Windows δεν δίνουν ημερομηνία. Συμβαίνει συχνά όταν έχεις άλλο antivirus' }
    } catch { Add-Row 'Microsoft Defender' '' 'Άγνωστο' 'Δεν διαβάζεται' }
    try {
        $names = @{}; foreach ($t in Get-MpThreat -ErrorAction Stop) { $names["$($t.ThreatID)"] = $t.ThreatName }
        $found = @(Get-MpThreatDetection -ErrorAction Stop | Sort-Object InitialDetectionTime -Descending | Select-Object -First 100)
        if (-not $found.Count) { Add-Row 'Εντοπισμοί Defender' 'Δεν υπάρχει καταγεγραμμένος εντοπισμός' '' '' }
        foreach ($d in $found) {
            Add-Row 'Εντοπισμοί Defender' ($names["$($d.ThreatID)"] ?? "ThreatID $($d.ThreatID)") 'Εντοπίστηκε' "$(Format-When $d.InitialDetectionTime) · $(@($d.Resources) -join '; ')"
        }
    } catch { Add-Row 'Εντοπισμοί Defender' '' 'Άγνωστο' 'Δεν διαβάζονται (δοκίμασε VEAGLE-Admin.bat)' }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: browser add-ons
# Reads only the extension description files of the current user. No history, cookies or passwords.
function Read-JsonFile ($file) { try { Get-Content -LiteralPath $file -Raw -ErrorAction Stop | ConvertFrom-Json -AsHashtable } catch { $null } }
# Διαβάζει από τις ρυθμίσεις του προφίλ ΜΟΝΟ αν κάθε επέκταση είναι ανοιχτή.
function Get-ChromiumStates ($profilePath) {
    $states = @{}
    foreach ($file in 'Preferences', 'Secure Preferences') {
        $j = Read-JsonFile (Join-Path $profilePath $file)
        if (-not $j) { continue }
        $all = $j['extensions']?['settings']
        if (-not $all) { continue }
        foreach ($id in @($all.Keys)) {
            $e = $all[$id]
            if ($e -isnot [System.Collections.IDictionary]) { continue }
            $why = @($e['disable_reasons'] | Where-Object { $_ })   # λίστα ή αριθμός, ανάλογα με την έκδοση
            if ($why.Count -or ($null -ne $e['state'] -and [int]$e['state'] -eq 0)) { $states[$id] = 'Όχι' }
            elseif (-not $states.ContainsKey($id) -and ($null -ne $e['state'] -or $e['path'] -or $e['location'])) { $states[$id] = 'Ναι' }
        }
    }
    $states
}
function Tool-Addons {
    $rows = [System.Collections.Generic.List[object]]::new()
    $local = [Environment]::GetFolderPath('LocalApplicationData'); $roam = [Environment]::GetFolderPath('ApplicationData')
    $browsers = [ordered]@{ Chrome = 'Google\Chrome\User Data'; Edge = 'Microsoft\Edge\User Data'; Brave = 'BraveSoftware\Brave-Browser\User Data' }
    foreach ($b in $browsers.Keys) {
        if (-not $local) { break }
        $base = Join-Path $local $browsers[$b]
        if (-not (Test-Path -LiteralPath $base)) { continue }
        foreach ($prof in Get-ChildItem -LiteralPath $base -Directory -ErrorAction SilentlyContinue | Where-Object { $_.Name -eq 'Default' -or $_.Name -like 'Profile *' }) {
            $extRoot = Join-Path $prof.FullName 'Extensions'
            $on = Get-ChromiumStates $prof.FullName
            foreach ($ext in Get-ChildItem -LiteralPath $extRoot -Directory -ErrorAction SilentlyContinue) {
                $ver = Get-ChildItem -LiteralPath $ext.FullName -Directory -ErrorAction SilentlyContinue | Sort-Object LastWriteTime | Select-Object -Last 1
                if (-not $ver) { continue }
                $m = Read-JsonFile (Join-Path $ver.FullName 'manifest.json')
                if (-not $m) { continue }
                $name = "$($m['name'])"
                if ($name -match '^__MSG_(.+)__$') {
                    $key = $Matches[1]
                    $msg = Read-JsonFile (Join-Path $ver.FullName "_locales\$($m['default_locale'])\messages.json")
                    if ($msg) { foreach ($k in $msg.Keys) { if ($k -eq $key) { $name = "$($msg[$k]['message'])"; break } } }
                }
                $perm = @($m['permissions']) + @($m['host_permissions']) | Where-Object { $_ -is [string] }
                $rows.Add([pscustomobject]@{ Browser = $b; Profile = $prof.Name; Name = $name; Version = "$($m['version'])"; Enabled = ($on[$ext.Name] ?? 'Άγνωστο'); Permissions = ($perm -join ', '); Id = $ext.Name })
            }
        }
    }
    $ffRoot = if ($roam) { Join-Path $roam 'Mozilla\Firefox\Profiles' } else { $null }
    foreach ($prof in @(if ($ffRoot) { Get-ChildItem -LiteralPath $ffRoot -Directory -ErrorAction SilentlyContinue })) {
        $j = Read-JsonFile (Join-Path $prof.FullName 'extensions.json')
        foreach ($a in @($j.addons)) {
            if (-not $a -or $a['type'] -ne 'extension' -or $a['location'] -ne 'app-profile') { continue }
            $perm = @()
            if ($a['userPermissions']) { $perm = @($a['userPermissions']['permissions']) + @($a['userPermissions']['origins']) }
            $rows.Add([pscustomobject]@{ Browser = 'Firefox'; Profile = $prof.Name; Name = "$($a['defaultLocale']['name'])"; Version = "$($a['version'])"
                Enabled = if ($a['active']) { 'Ναι' } else { 'Όχι' }; Permissions = (@($perm | Where-Object { $_ }) -join ', '); Id = "$($a['id'])" })
        }
    }
    Ok @($rows | Sort-Object Browser, Name)
}

# ---------------------------------------------------------------- network helpers
function Send-Ping ([string]$target, [int]$timeoutMs = 1500, [int]$ttl = 0) {
    $p = [System.Net.NetworkInformation.Ping]::new()
    try {
        if ($ttl) { return $p.Send($target, $timeoutMs, [byte[]]::new(32), [System.Net.NetworkInformation.PingOptions]::new($ttl, $true)) }
        return $p.Send($target, $timeoutMs)
    } catch { return $null } finally { $p.Dispose() }
}
function Test-TcpPort ($address, [int]$port, [int]$timeoutMs = 1500) {
    $c = $null
    try {
        $c = [System.Net.Sockets.TcpClient]::new(([System.Net.IPAddress]$address).AddressFamily)
        $t = $c.ConnectAsync([System.Net.IPAddress]$address, $port)
        if (-not $t.Wait($timeoutMs)) { return 'timeout' }
        return 'open'
    } catch {
        $x = $_.Exception
        while ($x.InnerException) { $x = $x.InnerException }
        if ($x -is [System.Net.Sockets.SocketException] -and $x.SocketErrorCode -eq 'ConnectionRefused') { return 'closed' }
        return 'error'
    } finally { if ($c) { $c.Dispose() } }
}
function Resolve-Name ([string]$name, [int]$timeoutMs = 4000) {
    $ip = [System.Net.IPAddress]$null
    if ([System.Net.IPAddress]::TryParse($name, [ref]$ip)) { return @($ip) }
    try { $t = [System.Net.Dns]::GetHostAddressesAsync($name); if ($t.Wait($timeoutMs)) { return @($t.Result) } } catch {}
    @()
}
function Test-HostName ($h) { $h -and $h.Length -le 253 -and $h -match '^[\p{L}\p{N}][\p{L}\p{N}._-]*$|^[0-9a-fA-F:.%]+$' }

# ---------------------------------------------------------------- tool: network doctor
function Get-NetCards {
    foreach ($n in [System.Net.NetworkInformation.NetworkInterface]::GetAllNetworkInterfaces()) {
        if ("$($n.OperationalStatus)" -ne 'Up' -or "$($n.NetworkInterfaceType)" -in 'Loopback', 'Tunnel') { continue }
        $p = $n.GetIPProperties()
        [pscustomobject]@{
            Name = $n.Name
            IPv4 = @($p.UnicastAddresses | Where-Object { "$($_.Address.AddressFamily)" -eq 'InterNetwork' } | ForEach-Object { "$($_.Address)" })
            Gateway = @($p.GatewayAddresses | ForEach-Object { $_.Address } | Where-Object { "$($_.AddressFamily)" -eq 'InterNetwork' -and "$_" -ne '0.0.0.0' } | ForEach-Object { "$_" })
        }
    }
}
function Test-WebPage {
    try {
        $h = [System.Net.Http.HttpClientHandler]::new(); $h.AllowAutoRedirect = $false
        $c = [System.Net.Http.HttpClient]::new($h); $c.Timeout = [timespan]::FromSeconds(6)
        try {
            $text = $c.GetStringAsync('http://www.msftconnecttest.com/connecttest.txt').GetAwaiter().GetResult()
            if ($text.Trim() -eq 'Microsoft Connect Test') { 'ok' } else { 'other' }
        } finally { $c.Dispose() }
    } catch { if ("$($_.Exception.Message)" -match '\b30\d\b') { 'other' } else { 'fail' } }
}
function Tool-NetDoctor {
    $rows = [System.Collections.Generic.List[object]]::new()
    function Step ($name, $state, $detail, $advice = '') { $rows.Add([pscustomobject]@{ Step = $name; Result = $state; Detail = $detail; Advice = $advice }) }
    function Done ($verdict, $advice, $state) {
        $first = [pscustomobject]@{ Step = 'ΣΥΜΠΕΡΑΣΜΑ'; Result = $state; Detail = $verdict; Advice = $advice }
        Ok @(@($first) + @($rows))
    }
    $cards = @(Get-NetCards)
    $good = @($cards | Where-Object { @($_.IPv4 | Where-Object { $_ -notlike '169.254.*' }).Count })
    if (-not $good.Count) {
        if ($cards.Count) {
            Step '1. Κάρτα δικτύου' 'Πρόβλημα' (($cards | ForEach-Object { "$($_.Name): $($_.IPv4 -join ', ')" }) -join ' · ') 'Η κάρτα δεν πήρε διεύθυνση από το router.'
            return Done 'Ο υπολογιστής συνδέεται, αλλά δεν παίρνει διεύθυνση από το router.' 'Σβήσε το router, περίμενε 30 δευτερόλεπτα, άναψέ το και δοκίμασε ξανά.' 'Πρόβλημα'
        }
        Step '1. Κάρτα δικτύου' 'Πρόβλημα' 'Καμία συνδεδεμένη κάρτα δικτύου' ''
        return Done 'Ο υπολογιστής δεν είναι συνδεδεμένος σε δίκτυο.' 'Έλεγξε το καλώδιο ή συνδέσου στο Wi-Fi. Δες αν είναι ανοιχτή η λειτουργία πτήσης.' 'Πρόβλημα'
    }
    # η κάρτα με πύλη είναι αυτή που βγαίνει στο ίντερνετ
    $main = @($good | Where-Object { $_.Gateway.Count }) + @($good) | Select-Object -First 1
    Step '1. Κάρτα δικτύου' 'Εντάξει' "$($main.Name): $($main.IPv4 -join ', ')"
    $gw = $main.Gateway | Select-Object -First 1
    $gwOk = $false
    if ($gw) {
        foreach ($i in 1..2) { $r = Send-Ping $gw; if ($r -and "$($r.Status)" -eq 'Success') { $gwOk = $true; break } }
        if ($gwOk) { Step '2. Router' 'Εντάξει' "Απαντά ($gw, $($r.RoundtripTime) ms)" }
        else { Step '2. Router' 'Προσοχή' "Δεν απαντά στο ping ($gw)" 'Μερικά router δεν απαντούν ποτέ. Κοίτα τα επόμενα βήματα.' }
    } else { Step '2. Router' 'Προσοχή' 'Δεν ορίστηκε router (πύλη)' '' }
    $net = $null
    foreach ($ip in '1.1.1.1', '8.8.8.8') {
        $r = Send-Ping $ip
        if ($r -and "$($r.Status)" -eq 'Success') { $net = "Απαντά το $ip ($($r.RoundtripTime) ms)"; break }
        if ((Test-TcpPort $ip 443 2000) -eq 'open') { $net = "Συνδέεται με το $ip (το ping είναι κομμένο)"; break }
    }
    if ($net) { Step '3. Ίντερνετ' 'Εντάξει' $net } else { Step '3. Ίντερνετ' 'Πρόβλημα' 'Δεν απαντούν τα 1.1.1.1 και 8.8.8.8' '' }
    $dns = @(Resolve-Name 'www.microsoft.com')
    if ($dns.Count) { Step '4. DNS (ονόματα σε διευθύνσεις)' 'Εντάξει' "www.microsoft.com → $($dns[0])" } else { Step '4. DNS (ονόματα σε διευθύνσεις)' 'Πρόβλημα' 'Δεν βρίσκει τη διεύθυνση του www.microsoft.com' '' }
    $web = if ($dns.Count) { Test-WebPage } else { 'fail' }
    switch ($web) {
        'ok'    { Step '5. Ιστοσελίδα δοκιμής' 'Εντάξει' 'Ανοίγει κανονικά' }
        'other' { Step '5. Ιστοσελίδα δοκιμής' 'Προσοχή' 'Απαντά κάτι διαφορετικό από το αναμενόμενο' '' }
        default { Step '5. Ιστοσελίδα δοκιμής' 'Πρόβλημα' 'Δεν ανοίγει' '' }
    }
    if ($web -eq 'ok') { return Done 'Το ίντερνετ δουλεύει.' 'Αν μια συγκεκριμένη σελίδα δεν ανοίγει, μάλλον φταίει η ίδια. Αν αργεί, δοκίμασε το veagleTrace.' 'Εντάξει' }
    if (-not $net -and -not $dns.Count) {
        if ($gw -and -not $gwOk) { return Done 'Ο υπολογιστής δεν φτάνει στο router.' 'Έλεγξε καλώδιο ή Wi-Fi και κάνε επανεκκίνηση στο router.' 'Πρόβλημα' }
        return Done 'Το router μάλλον δεν έχει ίντερνετ.' 'Κάνε επανεκκίνηση στο router. Αν επιμένει, κάλεσε τον πάροχο.' 'Πρόβλημα'
    }
    if (-not $dns.Count) { return Done 'Υπάρχει ίντερνετ, αλλά δεν δουλεύει το DNS.' 'Κάνε επανεκκίνηση στον υπολογιστή και στο router. Δες και το veagleHosts. Αν επιμένει, ζήτα να αλλάξει ο DNS σε 1.1.1.1.' 'Πρόβλημα' }
    Done 'Υπάρχει δίκτυο, αλλά η σελίδα δοκιμής δεν άνοιξε κανονικά.' 'Αν είσαι σε ξενοδοχείο ή καφέ, άνοιξε τον browser και κάνε τη σύνδεση που ζητά. Αλλιώς δες proxy (veagleHosts) και antivirus.' 'Προσοχή'
}

# ---------------------------------------------------------------- tool: trace route
function Tool-Trace ($q) {
    $h = "$($q.host)".Trim()
    if (-not (Test-HostName $h)) { return Err 'Γράψε ένα όνομα ή μια διεύθυνση, π.χ. google.com' 400 }
    $ip = @(Resolve-Name $h | Sort-Object { "$($_.AddressFamily)" -ne 'InterNetwork' }) | Select-Object -First 1
    if (-not $ip) { return Err "Δεν βρέθηκε διεύθυνση για: $h" 400 }
    $rows = [System.Collections.Generic.List[object]]::new()
    $silent = 0
    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    foreach ($hop in 1..30) {
        $addr = $null; $times = @(); $status = $null
        foreach ($i in 1..3) {
            $sw = [System.Diagnostics.Stopwatch]::StartNew()
            $r = Send-Ping "$ip" 1000 $hop
            $sw.Stop()
            if ($r -and "$($r.Status)" -in 'Success', 'TtlExpired', 'TimeExceeded') {
                $addr = "$($r.Address)"; $status = "$($r.Status)"
                $times += if ($r.RoundtripTime) { [int]$r.RoundtripTime } else { [int]$sw.ElapsedMilliseconds }
            }
        }
        $name = ''
        if ($addr) { try { $t = [System.Net.Dns]::GetHostEntryAsync($addr); if ($t.Wait(700)) { $name = $t.Result.HostName } } catch {} }
        $rows.Add([pscustomobject]@{
            Hop = $hop; Address = $addr; Name = $name
            AvgMs = if ($times.Count) { [int]($times | Measure-Object -Average).Average } else { $null }
            Replies = "$($times.Count)/3"
            Note = if ($status -eq 'Success') { 'Φτάσαμε στον προορισμό' } elseif (-not $addr) { 'Δεν απάντησε (συχνά φυσιολογικό)' } else { '' }
        })
        if ($status -eq 'Success') { break }
        if ($addr) { $silent = 0 } else { $silent++ }
        if ($silent -ge 6 -or $clock.Elapsed.TotalSeconds -ge 60) { $rows[$rows.Count - 1].Note = 'Σταμάτησα εδώ: δεν απαντά άλλος'; break }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: hosts file and proxy
function Get-HostsPath { Join-Path "$env:SystemRoot" 'System32\drivers\etc\hosts' }
function Get-InternetSettings { Get-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Internet Settings' -ErrorAction SilentlyContinue }
function Tool-Hosts {
    $rows = [System.Collections.Generic.List[object]]::new()
    function Add-Item2 ($kind, $name, $value, $note = '') { $rows.Add([pscustomobject]@{ Kind = $kind; Name = $name; Value = $value; Note = $note }) }
    $s = Get-InternetSettings
    $on = [bool]($s.ProxyEnable)
    Add-Item2 'Proxy' 'Proxy των Windows' $(if ($on) { "$($s.ProxyServer)" } else { 'Κλειστό' }) $(if ($on) { 'Αν δεν τον έβαλες εσύ ή η δουλειά σου, ρώτα τεχνικό' } else { '' })
    if ($s.AutoConfigURL) { Add-Item2 'Proxy' 'Σενάριο αυτόματης ρύθμισης' "$($s.AutoConfigURL)" 'Αν δεν το αναγνωρίζεις, ρώτα τεχνικό' }
    foreach ($v in 'HTTP_PROXY', 'HTTPS_PROXY') { $x = [Environment]::GetEnvironmentVariable($v); if ($x) { Add-Item2 'Proxy' "Μεταβλητή $v" ($x -replace '//[^/@]+@', '//***@') } }
    $path = ''
    $count = 0
    try {
        $path = Get-HostsPath
        foreach ($line in Get-Content -LiteralPath $path -ErrorAction Stop) {
            $t = ($line -replace '#.*$', '').Trim()
            if (-not $t) { continue }
            $parts = $t -split '\s+'
            if ($parts.Count -lt 2) { continue }
            foreach ($n in $parts[1..($parts.Count - 1)]) {
                $count++
                if ($count -gt 2000) { break }
                $note = if ($parts[0] -in '0.0.0.0', '127.0.0.1', '::1', '::') { 'Μπλοκάρει αυτό το όνομα (ή δείχνει στον υπολογιστή σου)' } else { 'Στέλνει αυτό το όνομα σε άλλη διεύθυνση' }
                Add-Item2 'Αρχείο hosts' $n $parts[0] $note
            }
        }
        if (-not $count) { Add-Item2 'Αρχείο hosts' '(καμία δική σου εγγραφή)' '' 'Φυσιολογικό' }
        elseif ($count -gt 2000) { Add-Item2 'Αρχείο hosts' '(υπάρχουν κι άλλες)' '' 'Δείχνω τις πρώτες 2000' }
    } catch { Add-Item2 'Αρχείο hosts' '(δεν διαβάζεται)' $path $_.Exception.Message }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: port check (local network only)
function Test-LocalAddress ($ip) {
    if ([System.Net.IPAddress]::IsLoopback($ip)) { return $true }
    $b = $ip.GetAddressBytes()
    if ($b.Count -eq 4) {
        return ($b[0] -eq 10) -or ($b[0] -eq 192 -and $b[1] -eq 168) -or ($b[0] -eq 172 -and $b[1] -ge 16 -and $b[1] -le 31) -or ($b[0] -eq 169 -and $b[1] -eq 254)
    }
    $ip.IsIPv6LinkLocal -or (($b[0] -band 0xFE) -eq 0xFC)
}
function Tool-PortCheck ($q) {
    $h = "$($q.host)".Trim()
    if (-not (Test-HostName $h)) { return Err 'Γράψε τη διεύθυνση της συσκευής, π.χ. 192.168.1.1' 400 }
    $ports = @("$($q.ports)" -split '[,;\s]+' | Where-Object { $_ -match '^\d{1,5}$' } | ForEach-Object { [int]$_ } | Where-Object { $_ -ge 1 -and $_ -le 65535 } | Select-Object -Unique)
    if (-not $ports.Count) { return Err 'Γράψε τουλάχιστον μία θύρα, π.χ. 80, 443' 400 }
    if ($ports.Count -gt 20) { return Err 'Έως 20 θύρες τη φορά.' 400 }
    $ip = @(Resolve-Name $h | Sort-Object { "$($_.AddressFamily)" -ne 'InterNetwork' }) | Select-Object -First 1
    if (-not $ip) { return Err "Δεν βρέθηκε διεύθυνση για: $h" 400 }
    if (-not (Test-LocalAddress $ip)) { return Err 'Ελέγχω μόνο συσκευές του τοπικού σου δικτύου (π.χ. 192.168.x.x).' 400 }
    $names = @{ 21 = 'FTP'; 22 = 'SSH'; 23 = 'Telnet'; 25 = 'SMTP'; 53 = 'DNS'; 80 = 'Ιστοσελίδα (HTTP)'; 139 = 'NetBIOS'; 443 = 'Ιστοσελίδα (HTTPS)'; 445 = 'Κοινόχρηστοι φάκελοι'
        515 = 'Εκτύπωση (LPD)'; 554 = 'Κάμερα (RTSP)'; 631 = 'Εκτύπωση (IPP)'; 1433 = 'SQL Server'; 3306 = 'MySQL'; 3389 = 'Απομακρυσμένη επιφάνεια'; 5900 = 'VNC'; 8080 = 'Ιστοσελίδα (8080)'; 9100 = 'Εκτύπωση (RAW)' }
    $rows = foreach ($p in $ports) {
        $state = Test-TcpPort "$ip" $p 1500
        [pscustomobject]@{
            Host = $h; Address = "$ip"; Port = $p; Service = $names[$p]
            State = @{ open = 'Ανοιχτή'; closed = 'Κλειστή'; timeout = 'Δεν απαντά'; error = 'Δεν γίνεται σύνδεση' }[$state]
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: devices with problems
$script:DeviceCodes = @{
    1 = 'Δεν έχει ρυθμιστεί σωστά|Ενημέρωσε τον οδηγό'; 3 = 'Ο οδηγός μπορεί να είναι κατεστραμμένος|Εγκατάστησε ξανά τον οδηγό'
    10 = 'Η συσκευή δεν μπορεί να ξεκινήσει|Επανεκκίνηση, μετά ενημέρωση οδηγού'; 12 = 'Συγκρούεται με άλλη συσκευή|Ρώτα τεχνικό'
    14 = 'Χρειάζεται επανεκκίνηση|Κάνε επανεκκίνηση'; 18 = 'Πρέπει να ξαναμπεί ο οδηγός|Εγκατάστησε ξανά τον οδηγό'
    19 = 'Χαλασμένες ρυθμίσεις στο μητρώο|Απεγκατάσταση της συσκευής και επανεκκίνηση'; 21 = 'Τα Windows την αφαιρούν|Περίμενε και κάνε επανεκκίνηση'
    22 = 'Είναι απενεργοποιημένη|Αν δεν την απενεργοποίησες εσύ επίτηδες, ενεργοποίησέ τη από τη Διαχείριση συσκευών'; 24 = 'Δεν υπάρχει ή δεν δουλεύει σωστά|Έλεγξε τη σύνδεση'
    28 = 'Δεν έχει εγκατεστημένο οδηγό|Βάλε τον οδηγό του κατασκευαστή'; 29 = 'Είναι κλειστή από το BIOS|Ρώτα τεχνικό'
    31 = 'Δεν φορτώνει σωστά|Ενημέρωσε τον οδηγό'; 32 = 'Η υπηρεσία του οδηγού είναι κλειστή|Εγκατάστησε ξανά τον οδηγό'
    37 = 'Ο οδηγός απέτυχε να ξεκινήσει|Εγκατάστησε ξανά τον οδηγό'; 38 = 'Μένει φορτωμένος ο παλιός οδηγός|Κάνε επανεκκίνηση'
    39 = 'Ο οδηγός λείπει ή είναι χαλασμένος|Εγκατάστησε ξανά τον οδηγό'; 41 = 'Ο οδηγός φορτώθηκε αλλά η συσκευή δεν βρέθηκε|Έλεγξε τη σύνδεση'
    43 = 'Η συσκευή ανέφερε πρόβλημα|Βγάλε και ξαναβάλε τη συσκευή, δοκίμασε άλλη θύρα, ενημέρωσε τον οδηγό'; 44 = 'Ένα πρόγραμμα τη σταμάτησε|Κάνε επανεκκίνηση'
    45 = 'Δεν είναι συνδεδεμένη τώρα|Σύνδεσέ τη'; 47 = 'Ετοιμάστηκε για αφαίρεση|Βγάλε και ξαναβάλε τη συσκευή'
    48 = 'Ο οδηγός μπλοκαρίστηκε|Βρες νεότερο οδηγό'; 52 = 'Ο οδηγός δεν έχει έγκυρη υπογραφή|Βρες υπογεγραμμένο οδηγό από τον κατασκευαστή'
}
function Tool-DeviceProblems {
    $rows = foreach ($d in Get-CimInstance Win32_PnPEntity -Filter 'ConfigManagerErrorCode <> 0' -ErrorAction Stop) {
        $c = [int]$d.ConfigManagerErrorCode
        $t = if ($script:DeviceCodes[$c]) { $script:DeviceCodes[$c] -split '\|' } else { 'Άλλο πρόβλημα', 'Στείλε τον κωδικό σε τεχνικό' }
        [pscustomobject]@{
            Name = if ($d.Name) { $d.Name } else { 'Άγνωστη συσκευή' }; Code = $c; Meaning = $t[0]; Advice = $t[1]
            Class = $d.PNPClass; Maker = $d.Manufacturer; Id = $d.DeviceID
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: memory
function Tool-Ram {
    $types = @{ 20 = 'DDR'; 21 = 'DDR2'; 24 = 'DDR3'; 26 = 'DDR4'; 27 = 'LPDDR'; 28 = 'LPDDR2'; 29 = 'LPDDR3'; 30 = 'LPDDR4'; 34 = 'DDR5'; 35 = 'LPDDR5' }
    $forms = @{ 8 = 'DIMM (σταθερού)'; 12 = 'SODIMM (laptop)' }
    $mods = @(Get-CimInstance Win32_PhysicalMemory -ErrorAction Stop)
    $slots = [int](@(Get-CimInstance Win32_PhysicalMemoryArray -ErrorAction SilentlyContinue) | Measure-Object MemoryDevices -Sum).Sum
    $total = [int64]($mods | Measure-Object Capacity -Sum).Sum
    $rows = [System.Collections.Generic.List[object]]::new()
    $free = if ($slots -ge $mods.Count) { "$($slots - $mods.Count) ελεύθερες" } else { 'άγνωστες ελεύθερες' }
    $rows.Add([pscustomobject]@{ Slot = 'ΣΥΝΟΛΟ'; Size = $total; Type = ''; Speed = $null; MaxSpeed = $null; Form = ''; Maker = ''; Part = ''
        Note = if ($slots) { "$($mods.Count) γεμάτες από $slots υποδοχές ($free), όπως τις δηλώνει η μητρική" } else { "$($mods.Count) κομμάτια μνήμης" } })
    foreach ($m in $mods) {
        $now = [int]$m.ConfiguredClockSpeed; $max = [int]$m.Speed
        $rows.Add([pscustomobject]@{
            Slot = (@($m.BankLabel, $m.DeviceLocator) | Where-Object { $_ }) -join ' · '
            Size = [int64]$m.Capacity; Type = $types[[int]$m.SMBIOSMemoryType]
            Speed = if ($now) { $now } else { $null }; MaxSpeed = if ($max) { $max } else { $null }
            Form = $forms[[int]$m.FormFactor]; Maker = "$($m.Manufacturer)".Trim(); Part = "$($m.PartNumber)".Trim()
            Note = if ($now -and $max -and $now -lt $max) { 'Τρέχει πιο αργά από όσο μπορεί (ρύθμιση BIOS ή όριο του υπολογιστή)' } else { '' }
        })
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: printers
function Tool-Printers {
    $states = @{ 1 = 'Άλλο'; 2 = 'Άγνωστο'; 3 = 'Έτοιμος'; 4 = 'Τυπώνει'; 5 = 'Προθερμαίνεται'; 6 = 'Σταμάτησε'; 7 = 'Εκτός σύνδεσης' }
    $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($p in Get-CimInstance Win32_Printer -ErrorAction Stop) {
        $jobs = @()
        try { $jobs = @(Get-PrintJob -PrinterName $p.Name -ErrorAction Stop) } catch {}
        $state = if ($p.WorkOffline) { 'Εκτός σύνδεσης' } else { $states[[int]$p.PrinterStatus] }
        $rows.Add([pscustomobject]@{ Kind = 'Εκτυπωτής'; Name = $p.Name; State = $state; Default = if ($p.Default) { 'Ναι' } else { '' }
            Jobs = $jobs.Count; Port = $p.PortName; Driver = $p.DriverName; Time = $null })
        foreach ($j in $jobs) {
            $rows.Add([pscustomobject]@{ Kind = '↳ Εργασία σε αναμονή'; Name = $j.DocumentName; State = "$($j.JobStatus)"; Default = ''
                Jobs = $null; Port = $p.Name; Driver = "$($j.UserName)"; Time = (Format-When $j.SubmittedTime) })
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: local accounts
function Get-AdminNames {
    $g = Get-CimInstance Win32_Group -Filter "SID='S-1-5-32-544' AND LocalAccount=TRUE" -ErrorAction Stop
    @($g | Get-CimAssociatedInstance -Association Win32_GroupUser -ErrorAction Stop | ForEach-Object { $_.Name })
}
function Tool-Accounts {
    $users = @(Get-CimInstance Win32_UserAccount -Filter 'LocalAccount=TRUE' -ErrorAction Stop)
    $admins = $null; try { $admins = @(Get-AdminNames) } catch {}
    $last = @{}; try { foreach ($u in Get-LocalUser -ErrorAction Stop) { $last[$u.Name] = $u.LastLogon } } catch {}
    $rows = foreach ($u in $users) {
        [pscustomobject]@{
            Name = $u.Name; FullName = $u.FullName
            Enabled = if ($u.Disabled) { 'Όχι' } else { 'Ναι' }
            Admin = if ($null -eq $admins) { 'Άγνωστο' } elseif ($u.Name -in $admins) { 'Ναι' } else { 'Όχι' }
            PasswordRequired = if ($u.PasswordRequired) { 'Ναι' } else { 'Όχι' }
            LastLogon = Format-When $last[$u.Name]; Description = $u.Description
        }
    }
    # διαχειριστές που δεν είναι τοπικοί λογαριασμοί (π.χ. λογαριασμοί domain)
    $extra = foreach ($a in @($admins | Where-Object { $_ -and $_ -notin @($users.Name) })) {
        [pscustomobject]@{ Name = $a; FullName = ''; Enabled = ''; Admin = 'Ναι'; PasswordRequired = ''; LastLogon = $null; Description = 'Μέλος των διαχειριστών (όχι τοπικός λογαριασμός)' }
    }
    Ok @(@($rows) + @($extra) | Where-Object { $_ })
}

# ---------------------------------------------------------------- tool: restore points
function Tool-Restore {
    if (-not $script:IsAdmin) { return Err 'Θέλει διαχειριστή: κλείσε το μαύρο παράθυρο και άνοιξε το VEAGLE-Admin.bat.' 403 }
    $types = @{ 0 = 'Εγκατάσταση προγράμματος'; 1 = 'Απεγκατάσταση προγράμματος'; 10 = 'Εγκατάσταση οδηγού'; 12 = 'Αλλαγή ρυθμίσεων'; 13 = 'Ακυρωμένη ενέργεια'; 7 = 'Σημείο ελέγχου' }
    $rows = foreach ($r in Get-CimInstance -Namespace 'root/default' -ClassName SystemRestore -ErrorAction Stop) {
        $when = "$($r.CreationTime)"
        if ($when -match '^(\d{14})\.\d+([+-]\d{3})$') {
            $utc = [datetime]::ParseExact($Matches[1], 'yyyyMMddHHmmss', [cultureinfo]::InvariantCulture).AddMinutes(-[int]$Matches[2])
            $when = Format-When ([datetime]::SpecifyKind($utc, 'Utc').ToLocalTime())
        }
        [pscustomobject]@{ Date = $when; Description = $r.Description; Type = $types[[int]$r.RestorePointType] ?? "Τύπος $($r.RestorePointType)"; Number = [int]$r.SequenceNumber }
    }
    Ok @($rows | Sort-Object Number -Descending)
}

# ---------------------------------------------------------------- tool: activation status (never the key)
function Tool-License {
    $apps = @{ '55c92734-d682-4d71-983e-d6ec3f16059f' = 'Windows'; '0ff1ce15-a989-479d-af46-f275c6370663' = 'Office' }
    $states = @{ 0 = 'Χωρίς άδεια'; 1 = 'Ενεργοποιημένο'; 2 = 'Περίοδος χάριτος'; 3 = 'Περίοδος χάριτος (άλλαξε υλικό ή έληξε)'; 4 = 'Περίοδος χάριτος (μη γνήσιο)'; 5 = 'Ειδοποίηση: δεν είναι ενεργοποιημένο'; 6 = 'Παρατεταμένη χάρη' }
    $rows = foreach ($p in Get-CimInstance -Query 'SELECT Name, Description, ApplicationID, LicenseStatus, GracePeriodRemaining FROM SoftwareLicensingProduct WHERE PartialProductKey IS NOT NULL' -ErrorAction Stop) {
        $app = $apps["$($p.ApplicationID)".ToLower()]
        if (-not $app) { continue }
        $mins = [int64]$p.GracePeriodRemaining
        [pscustomobject]@{
            Product = $app; Edition = $p.Name; State = $states[[int]$p.LicenseStatus]
            Channel = if ($p.Description -match '\b(OEM\w*|RETAIL|VOLUME_\w+)') { $Matches[1] } else { '' }
            DaysLeft = if ($mins -gt 0) { [int][math]::Floor($mins / 1440) } else { $null }
        }
    }
    Ok @($rows)
}

# ---------------------------------------------------------------- folder scanning (read only)
$script:CloudMask = 0x1000 -bor 0x40000 -bor 0x400000   # αρχεία που βρίσκονται μόνο στο cloud
function Get-ScanRoot ($q, $default) {
    $path = Get-InputPath $q $default
    if ($path -match '^[\\/]{2}') { return @{ Error = 'Δίνεις μόνο φάκελο αυτού του υπολογιστή (όχι διαδρομή δικτύου).' } }
    if ($path -match '^[A-Za-z]:$') { $path += '\' }
    if (-not (Test-Path -LiteralPath $path -PathType Container)) { return @{ Error = "Δεν βρέθηκε ο φάκελος: $path" } }
    @{ Path = (Get-Item -LiteralPath $path -Force).FullName }
}
# Όλα τα αρχεία κάτω από τον φάκελο, χωρίς junctions. Το AppData παραλείπεται όταν ζητηθεί.
function Get-Files ($path, [switch]$SkipAppData) {
    $opt = [System.IO.EnumerationOptions]::new()
    $opt.IgnoreInaccessible = $true
    $opt.AttributesToSkip = [System.IO.FileAttributes]::ReparsePoint
    $top = [System.IO.DirectoryInfo]::new($path)
    $top.EnumerateFiles('*', $opt)
    $subs = $top.EnumerateDirectories('*', $opt)
    foreach ($d in $subs) {
        if ($SkipAppData -and $d.Name -eq 'AppData') { continue }
        $deep = [System.IO.EnumerationOptions]::new()
        $deep.IgnoreInaccessible = $true
        $deep.AttributesToSkip = [System.IO.FileAttributes]::ReparsePoint
        $deep.RecurseSubdirectories = $true
        try { $d.EnumerateFiles('*', $deep) } catch {}
    }
}

# ---------------------------------------------------------------- tool: biggest files
function Tool-BigFiles ($q) {
    $r = Get-ScanRoot $q ([Environment]::GetFolderPath('UserProfile'))
    if ($r.Error) { return Err $r.Error 400 }
    $top = 100
    $heap = [System.Collections.Generic.PriorityQueue[System.IO.FileInfo, long]]::new()
    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    $partial = $false
    Get-Files $r.Path | ForEach-Object {
        if ($partial) { return }
        if ($heap.Count -lt $top) { $heap.Enqueue($_, $_.Length) } else { $null = $heap.EnqueueDequeue($_, $_.Length) }
        if ($clock.Elapsed.TotalSeconds -ge 60) { $partial = $true }
    }
    $list = [System.Collections.Generic.List[object]]::new()
    while ($heap.Count) {
        $f = $heap.Dequeue()
        $list.Add([pscustomobject]@{ Size = [int64]$f.Length; Name = $f.Name; Modified = (Format-When $f.LastWriteTime)
            Cloud = if ([int]$f.Attributes -band $script:CloudMask) { 'Μόνο στο cloud' } else { '' }; Path = $f.FullName })
    }
    $list.Reverse()
    if ($partial) { $list.Insert(0, [pscustomobject]@{ Size = $null; Name = 'ΜΕΡΙΚΟ ΑΠΟΤΕΛΕΣΜΑ (όριο χρόνου): διάλεξε μικρότερο φάκελο'; Modified = $null; Cloud = ''; Path = '' }) }
    Ok @($list)
}

# ---------------------------------------------------------------- tool: duplicate files
function Tool-Duplicates ($q) {
    $default = Join-Path ([Environment]::GetFolderPath('UserProfile')) 'Downloads'
    $r = Get-ScanRoot $q $default
    if ($r.Error) { return Err $r.Error 400 }
    $minMB = 1.0
    if ("$($q.min)" -match '^\d{1,6}$') { $minMB = [double]$q.min }
    $min = [int64]([math]::Max($minMB * 1MB, 1))
    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    $bySize = @{}; $partial = $false
    Get-Files $r.Path -SkipAppData | ForEach-Object {
        if ($partial) { return }
        if ($_.Length -ge $min -and -not ([int]$_.Attributes -band $script:CloudMask)) {
            if (-not $bySize.ContainsKey($_.Length)) { $bySize[$_.Length] = [System.Collections.Generic.List[object]]::new() }
            $bySize[$_.Length].Add($_)
        }
        if ($clock.Elapsed.TotalSeconds -ge 45) { $partial = $true }
    }
    $rows = [System.Collections.Generic.List[object]]::new()
    $group = 0
    # τα μεγάλα πρώτα: εκεί κερδίζεται ο περισσότερος χώρος
    foreach ($size in @($bySize.Keys | Where-Object { $bySize[$_].Count -gt 1 } | Sort-Object -Descending)) {
        if ($clock.Elapsed.TotalSeconds -ge 90) { $partial = $true; break }
        $byHash = @{}
        foreach ($f in $bySize[$size]) {
            if ($clock.Elapsed.TotalSeconds -ge 90) { $partial = $true; break }
            try { $h = (Get-FileHash -LiteralPath $f.FullName -Algorithm SHA256 -ErrorAction Stop).Hash } catch { continue }
            if (-not $byHash.ContainsKey($h)) { $byHash[$h] = [System.Collections.Generic.List[object]]::new() }
            $byHash[$h].Add($f)
        }
        foreach ($h in $byHash.Keys) {
            if ($byHash[$h].Count -lt 2) { continue }
            $group++
            foreach ($f in $byHash[$h]) {
                $rows.Add([pscustomobject]@{ Group = $group; Copies = $byHash[$h].Count; Size = [int64]$size; Name = $f.Name; Modified = (Format-When $f.LastWriteTime); Path = $f.FullName })
            }
        }
        if ($rows.Count -ge 2000) { $partial = $true; break }
    }
    if ($partial) { $rows.Insert(0, [pscustomobject]@{ Group = $null; Copies = $null; Size = $null; Name = 'ΜΕΡΙΚΟ ΑΠΟΤΕΛΕΣΜΑ (όριο χρόνου ή πλήθους): διάλεξε μικρότερο φάκελο'; Modified = $null; Path = '' }) }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: recently changed files
function Tool-Recent ($q) {
    $r = Get-ScanRoot $q ([Environment]::GetFolderPath('UserProfile'))
    if ($r.Error) { return Err $r.Error 400 }
    $since = Get-Since $q 7
    $found = [System.Collections.Generic.List[object]]::new()
    $clock = [System.Diagnostics.Stopwatch]::StartNew()
    $partial = $false
    Get-Files $r.Path -SkipAppData | ForEach-Object {
        if ($partial) { return }
        if ($_.LastWriteTime -ge $since -or $_.CreationTime -ge $since) { $found.Add($_) }
        if ($clock.Elapsed.TotalSeconds -ge 60 -or $found.Count -ge 20000) { $partial = $true }
    }
    $rows = [System.Collections.Generic.List[object]]::new()
    foreach ($f in @($found | Sort-Object { if ($_.CreationTime -gt $_.LastWriteTime) { $_.CreationTime } else { $_.LastWriteTime } } -Descending | Select-Object -First 500)) {
        $new = $f.CreationTime -ge $since
        $when = if ($f.CreationTime -gt $f.LastWriteTime) { $f.CreationTime } else { $f.LastWriteTime }
        $rows.Add([pscustomobject]@{ Time = (Format-When $when); Kind = if ($new) { 'Νέο εδώ' } else { 'Άλλαξε' }; Name = $f.Name; Size = [int64]$f.Length; Path = $f.FullName })
    }
    if ($partial) { $rows.Insert(0, [pscustomobject]@{ Time = $null; Kind = ''; Name = 'ΜΕΡΙΚΟ ΑΠΟΤΕΛΕΣΜΑ (όριο χρόνου ή πλήθους): διάλεξε μικρότερο φάκελο'; Size = $null; Path = '' }) }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: service checks (read only)
function Get-ServiceExe ($line) {
    $t = "$line".Trim()
    if ($t -match '^"([^"]+)"') { return $Matches[1] }
    if ($t -match '^(.+?\.(?:exe|com|bat|cmd))(?=\s|$)') { return $Matches[1] }
    ($t -split '\s+')[0]
}
# Η διαδρομή όπως είναι γραμμένη στο μητρώο (χωρίς αλλαγές).
function Get-ServiceImagePath ($name) {
    $k = Get-Item -LiteralPath "HKLM:\SYSTEM\CurrentControlSet\Services\$name" -ErrorAction Stop
    "$($k.GetValue('ImagePath', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames))"
}
function Tool-ServiceCheck {
    $rows = [System.Collections.Generic.List[object]]::new()
    function Add-Hit ($check, $s, $path, $meaning, $advice) {
        $rows.Add([pscustomobject]@{ Result = 'Προσοχή'; Check = $check; Name = $s.Name; DisplayName = $s.DisplayName; State = $s.State; Account = $s.StartName; Path = $path; Meaning = $meaning; Advice = $advice })
    }
    $all = @(Get-CimInstance Win32_Service -ErrorAction Stop)
    $user = 0; $quote = 0; $unread = 0
    foreach ($s in $all) {
        $exe = Get-ServiceExe $s.PathName
        if ($s.State -eq 'Running' -and $s.StartName -match '^(LocalSystem|(NT AUTHORITY\\)?SYSTEM)$' -and $exe -match '^[A-Za-z]:\\Users\\') {
            $user++
            Add-Hit 'Πλήρη δικαιώματα από φάκελο χρήστη' $s $s.PathName 'Τρέχει με όλα τα δικαιώματα του συστήματος, αλλά το αρχείο της είναι σε φάκελο που αλλάζουν και απλοί χρήστες.' 'Αν δεν ξέρεις ποιο πρόγραμμα είναι, ρώτα τεχνικό. Μην τη σβήσεις στα τυφλά.'
        }
        if (-not $s.PathName) { continue }
        $raw = $null
        try { $raw = Get-ServiceImagePath $s.Name } catch {}
        $fromRegistry = [bool]$raw
        if (-not $raw) { $raw = "$($s.PathName)" }
        $raw = $raw.Trim()
        if ($raw.StartsWith('"') -or $raw -match '^(\\|System32\\|SysWOW64\\)') { continue }   # με εισαγωγικά, ή οδηγός
        $plainExe = [Environment]::ExpandEnvironmentVariables((Get-ServiceExe $raw))
        if ($plainExe -notmatch '\s' -or $plainExe -notmatch '\.(exe|com|bat|cmd)$') { continue }
        if (-not $fromRegistry) { $unread++ }
        $quote++
        $source = if ($fromRegistry) { 'Επιβεβαιώθηκε στο μητρώο.' } else { 'Το μητρώο δεν διαβάστηκε, φαίνεται μόνο από τη λίστα υπηρεσιών.' }
        Add-Hit 'Διαδρομή με κενά χωρίς εισαγωγικά' $s $raw "Τα Windows μπορεί να εκτελέσουν λάθος αρχείο, αν κάποιος βάλει ένα με παρόμοιο όνομα πιο ψηλά στη διαδρομή. $source" 'Ενημέρωσε ή εγκατάστησε ξανά το πρόγραμμα. Αν μένει, ζήτα από τεχνικό να βάλει εισαγωγικά.'
    }
    function Add-Ok ($check, $text) { $rows.Add([pscustomobject]@{ Result = 'Εντάξει'; Check = $check; Name = ''; DisplayName = ''; State = ''; Account = ''; Path = ''; Meaning = $text; Advice = '' }) }
    if (-not $user) { Add-Ok 'Πλήρη δικαιώματα από φάκελο χρήστη' "Δεν βρέθηκε καμία (ελέγχθηκαν $($all.Count) υπηρεσίες)." }
    if (-not $quote) { Add-Ok 'Διαδρομή με κενά χωρίς εισαγωγικά' "Δεν βρέθηκε καμία (ελέγχθηκαν $($all.Count) υπηρεσίες)." }
    Ok @($rows)
}

# ---------------------------------------------------------------- tool: listening ports (read only)
$script:PortInfo = @{
    21 = 'Πρόσεξε|FTP: μεταφορά αρχείων χωρίς κρυπτογράφηση'; 22 = 'Πρόσεξε|SSH: απομακρυσμένη σύνδεση με γραμμή εντολών'
    23 = 'Πρόσεξε|Telnet: παλιά απομακρυσμένη σύνδεση χωρίς κρυπτογράφηση'; 25 = 'Πρόσεξε|Αποστολή email (SMTP)'
    53 = 'Άγνωστο|DNS: ο υπολογιστής απαντά σε ερωτήσεις ονομάτων'; 80 = 'Πρόσεξε|Διακομιστής ιστοσελίδων (HTTP)'
    123 = 'Συνηθισμένο|Συγχρονισμός ώρας των Windows'; 135 = 'Συνηθισμένο|Εσωτερική υπηρεσία επικοινωνίας των Windows (RPC)'
    137 = 'Συνηθισμένο|Ονόματα υπολογιστών στο τοπικό δίκτυο (NetBIOS)'; 138 = 'Συνηθισμένο|Μηνύματα δικτύου των Windows (NetBIOS)'
    139 = 'Συνηθισμένο|Κοινόχρηστα αρχεία, ο παλιός τρόπος (NetBIOS)'; 443 = 'Πρόσεξε|Διακομιστής ιστοσελίδων (HTTPS) ή VPN'
    445 = 'Συνηθισμένο|Κοινόχρηστοι φάκελοι και εκτυπωτές. Σε δημόσιο Wi-Fi πρέπει να τα κόβει το τείχος προστασίας'
    500 = 'Συνηθισμένο|VPN των Windows (IPsec)'; 902 = 'Άγνωστο|VMware (εικονικές μηχανές)'; 912 = 'Άγνωστο|VMware (εικονικές μηχανές)'
    1433 = 'Πρόσεξε|Βάση δεδομένων SQL Server'; 1900 = 'Συνηθισμένο|Εύρεση συσκευών στο δίκτυο (τηλεόραση, router)'
    2869 = 'Συνηθισμένο|Εύρεση συσκευών στο δίκτυο (UPnP)'; 3306 = 'Πρόσεξε|Βάση δεδομένων MySQL'
    3389 = 'Πρόσεξε|Απομακρυσμένη επιφάνεια εργασίας: κάποιος άλλος μπορεί να συνδεθεί, αν έχει κωδικό'
    3478 = 'Άγνωστο|Διακομιστής για βιντεοκλήσεις (STUN/TURN)'; 3702 = 'Συνηθισμένο|Εύρεση εκτυπωτών και συσκευών (WS-Discovery)'
    67 = 'Άγνωστο|DHCP: μοιράζει διευθύνσεις σε άλλες συσκευές, π.χ. σε εικονικές μηχανές ή σε κοινή χρήση ίντερνετ'; 68 = 'Συνηθισμένο|Ζητά διεύθυνση δικτύου από το router (DHCP)'
    903 = 'Άγνωστο|VMware (εικονικές μηχανές)'; 913 = 'Άγνωστο|VMware (εικονικές μηχανές)'; 2177 = 'Συνηθισμένο|Προτεραιότητα ήχου και εικόνας στο δίκτυο (qWave των Windows)'
    2179 = 'Άγνωστο|Hyper-V: εικονικές μηχανές των Windows'
    4500 = 'Συνηθισμένο|VPN των Windows (IPsec)'; 5040 = 'Συνηθισμένο|Υπηρεσία των Windows για συνδεδεμένες συσκευές'
    5353 = 'Συνηθισμένο|Εύρεση συσκευών με όνομα (mDNS)'; 5355 = 'Συνηθισμένο|Εύρεση ονομάτων στο τοπικό δίκτυο (LLMNR)'
    5357 = 'Συνηθισμένο|Εύρεση συσκευών των Windows'; 5432 = 'Πρόσεξε|Βάση δεδομένων PostgreSQL'
    5900 = 'Πρόσεξε|VNC: κάποιος μπορεί να βλέπει και να χειρίζεται την οθόνη'; 5939 = 'Πρόσεξε|TeamViewer: απομακρυσμένη βοήθεια'
    5985 = 'Πρόσεξε|Απομακρυσμένη διαχείριση των Windows (WinRM)'; 7070 = 'Πρόσεξε|Συχνά το AnyDesk: απομακρυσμένη βοήθεια'
    7680 = 'Συνηθισμένο|Μοίρασμα ενημερώσεων των Windows μεταξύ υπολογιστών'; 8080 = 'Άγνωστο|Συχνά διακομιστής ιστοσελίδων κάποιου προγράμματος'
    27036 = 'Συνηθισμένο|Steam: παιχνίδι από άλλον υπολογιστή του σπιτιού'; 47001 = 'Συνηθισμένο|Εσωτερική υπηρεσία διαχείρισης των Windows'
}
function Tool-Listening {
    $procs = Get-ProcessMap
    $found = [ordered]@{}
    $all = @(foreach ($c in Get-NetTCPConnection -State Listen -ErrorAction Stop) { [pscustomobject]@{ Protocol = 'TCP'; C = $c } }) +
           @(foreach ($u in Get-NetUDPEndpoint -ErrorAction SilentlyContinue) { if ($u.LocalPort -lt 49152) { [pscustomobject]@{ Protocol = 'UDP'; C = $u } } })
    foreach ($x in $all) {
        $a = "$($x.C.LocalAddress)"
        if (-not $a -or $a -like '127.*' -or $a -eq '::1') { continue }   # μόνο ο ίδιος ο υπολογιστής
        $key = '{0}|{1:00000}|{2}' -f $x.Protocol, [int]$x.C.LocalPort, [int]$x.C.OwningProcess
        if (-not $found.Contains($key)) { $found[$key] = @{ Protocol = $x.Protocol; Port = [int]$x.C.LocalPort; PID = [int]$x.C.OwningProcess; Addresses = [System.Collections.Generic.List[string]]::new() } }
        if (-not $found[$key].Addresses.Contains($a)) { $found[$key].Addresses.Add($a) }
    }
    $rows = foreach ($f in $found.Values) {
        $p = $procs[$f.PID]
        $info = if ($script:PortInfo[$f.Port]) { $script:PortInfo[$f.Port] -split '\|' }
                elseif ($f.Port -ge 49152 -and $p.Name -in 'lsass', 'wininit', 'services', 'svchost', 'spoolsv') { 'Συνηθισμένο', 'Προσωρινή θύρα εσωτερικής υπηρεσίας των Windows' }
                elseif ($p.Name -eq 'svchost' -and $env:SystemRoot -and "$($p.Path)" -like "$env:SystemRoot\System32\*") { 'Άγνωστο', 'Την άνοιξε μια υπηρεσία των ίδιων των Windows. Συνήθως δεν χρειάζεται να κάνεις κάτι' }
                else { 'Άγνωστο', "Την άνοιξε το πρόγραμμα «$($p.Name ?? 'άγνωστο')». Αν δεν το αναγνωρίζεις, ρώτα τεχνικό" }
        [pscustomobject]@{ Level = $info[0]; Protocol = $f.Protocol; Port = $f.Port; Meaning = $info[1]; Process = $p.Name; PID = $f.PID; Addresses = $f.Addresses -join ', '; Path = $p.Path }
    }
    Ok @($rows | Sort-Object @{ e = { @{ 'Πρόσεξε' = 0; 'Άγνωστο' = 1; 'Συνηθισμένο' = 2 }[$_.Level] } }, Port, Protocol)
}

# ---------------------------------------------------------------- tool: VPN (read only)
$script:VpnFamilies = @(
    @('OpenVPN', 'OpenVPN', 'TAP-Windows|OpenVPN'), @('WireGuard', 'WireGuard', 'WireGuard'), @('NordVPN', 'NordVPN', 'NordLynx|NordVPN|TAP-NordVPN'),
    @('Proton VPN', 'Proton ?VPN', 'ProtonVPN|Proton VPN'), @('ExpressVPN', 'ExpressVPN', 'ExpressVPN'), @('Surfshark', 'Surfshark', 'Surfshark'),
    @('Fortinet (FortiClient)', 'FortiClient', 'Fortinet|FortiSSL'), @('Cisco VPN', 'Cisco (AnyConnect|Secure Client)', 'Cisco AnyConnect|Cisco Secure Client'),
    @('GlobalProtect', 'GlobalProtect', 'PANGP|GlobalProtect'), @('Check Point VPN', 'Check Point.*(VPN|Endpoint)', 'Check Point'),
    @('SonicWall VPN', 'SonicWall.*(VPN|NetExtender|Connect)', 'SonicWall'), @('Pulse / Ivanti VPN', '(Pulse|Ivanti) Secure', 'Juniper|Pulse Secure'),
    @('Tailscale', 'Tailscale', 'Tailscale'), @('ZeroTier', 'ZeroTier', 'ZeroTier'), @('Hamachi', 'Hamachi', 'Hamachi'), @('Radmin VPN', 'Radmin VPN', 'Radmin|Famatech'), @('SoftEther VPN', 'SoftEther', 'VPN Client Adapter')
)
function Tool-Vpn {
    $rows = [System.Collections.Generic.List[object]]::new()
    function Add-Vpn ($kind, $name, $state, $detail) { $rows.Add([pscustomobject]@{ Kind = $kind; Name = $name; State = $state; Detail = $detail }) }
    try {
        $win = @(Get-VpnConnection -ErrorAction SilentlyContinue) + @(Get-VpnConnection -AllUserConnection -ErrorAction SilentlyContinue)
        foreach ($v in $win) { if ($v) { Add-Vpn 'Σύνδεση των Windows' $v.Name $(if ("$($v.ConnectionStatus)" -eq 'Connected') { 'Συνδεδεμένο' } else { 'Αποσυνδεδεμένο' }) "$($v.ServerAddress)" } }
    } catch {}
    $cards = $null
    try { $cards = @(Get-NetAdapter -IncludeHidden -ErrorAction Stop) } catch {}
    $apps = @(Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKLM:\SOFTWARE\WOW6432Node\Microsoft\Windows\CurrentVersion\Uninstall\*', 'HKCU:\SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\*' -ErrorAction SilentlyContinue |
        ForEach-Object { "$($_.DisplayName)" } | Where-Object { $_ })
    foreach ($f in $script:VpnFamilies) {
        $app = @($apps | Where-Object { $_ -match $f[1] }) | Select-Object -First 1
        $mine = @($cards | Where-Object { "$($_.InterfaceDescription)" -match $f[2] })
        if (-not $app -and -not $mine.Count) { continue }
        $up = @($mine | Where-Object { "$($_.Status)" -eq 'Up' })
        $state = if ($null -eq $cards) { 'Άγνωστο' } elseif ($up.Count) { 'Συνδεδεμένο' } elseif ($mine.Count) { 'Αποσυνδεδεμένο' } else { 'Άγνωστο' }
        $detail = if ($mine.Count) { 'Κάρτα δικτύου: ' + (($mine | ForEach-Object { $_.InterfaceDescription } | Select-Object -Unique) -join ', ') } else { 'Δεν βρέθηκε δική του κάρτα δικτύου, άνοιξε το πρόγραμμα για να δεις' }
        Add-Vpn 'Πρόγραμμα VPN' ($app ?? $f[0]) $state $detail
    }
    if (-not $rows.Count) { Add-Vpn 'VPN' 'Δεν βρέθηκε VPN' '' 'Δεν αναγνωρίστηκε πρόγραμμα ή σύνδεση VPN' }
    Ok @($rows)
}

# ---------------------------------------------------------------- router
function Route-Api ($method, $path, $query, $body) {
    $seg = $path.TrimStart('/').Split('/')   # e.g. api/sniff/start
    try {
        switch -Regex ($path) {
            '^/api/sysinfo$'       { return Tool-SysInfo }
            '^/api/ports$'         { return Tool-Ports }
            '^/api/ports/kill$'    { return Tool-PortsKill $body }
            '^/api/ports/close$'   { return Tool-PortsClose $body }
            '^/api/ping$'          { return Tool-Ping $query }
            '^/api/resolve$'       { return Tool-Resolve $query }
            '^/api/dns$'           { return Tool-Dns $query }
            '^/api/route$'         { return Tool-Route }
            '^/api/adapters$'      { return Tool-Adapters }
            '^/api/wifi$'          { return Tool-Wifi $query }
            '^/api/lan$'           { return Tool-Lan }
            '^/api/shares$'        { return Tool-Shares $query }
            '^/api/whois$'         { return Tool-Whois $query }
            '^/api/latency$'       { return Tool-Latency }
            '^/api/process$'       { return Tool-Process }
            '^/api/services$'      { return Tool-Services }
            '^/api/startup$'       { return Tool-Startup }
            '^/api/tasks$'         { return Tool-Tasks }
            '^/api/drivers$'       { return Tool-Drivers }
            '^/api/usb$'           { return Tool-Usb }
            '^/api/installed$'     { return Tool-Installed }
            '^/api/events$'        { return Tool-Events $query }
            '^/api/drives$'        { return Tool-Drives }
            '^/api/sniff/\w+$'     { return Tool-Sniff $seg[2] $query $body }
            '^/api/bluescreen$'    { return Tool-BlueScreen $query }
            '^/api/crashes$'       { return Tool-Crashes $query }
            '^/api/ontimes$'       { return Tool-OnTimes $query }
            '^/api/updates$'       { return Tool-Updates $query }
            '^/api/boot$'          { return Tool-Boot $query }
            '^/api/wifihistory$'   { return Tool-WifiHistory $query }
            '^/api/diskhealth$'    { return Tool-DiskHealth }
            '^/api/folders$'       { return Tool-Folders $query }
            '^/api/hash$'          { return Tool-Hash $query }
            '^/api/battery$'       { return Tool-Battery }
            '^/api/monitors$'      { return Tool-Monitors }
            '^/api/security$'      { return Tool-Security }
            '^/api/addons$'        { return Tool-Addons }
            '^/api/netdoctor$'          { return Tool-NetDoctor }
            '^/api/trace$'              { return Tool-Trace $query }
            '^/api/hosts$'              { return Tool-Hosts }
            '^/api/portcheck$'          { return Tool-PortCheck $query }
            '^/api/deviceproblems$'     { return Tool-DeviceProblems }
            '^/api/ram$'                { return Tool-Ram }
            '^/api/printers$'           { return Tool-Printers }
            '^/api/accounts$'           { return Tool-Accounts }
            '^/api/restore$'            { return Tool-Restore }
            '^/api/license$'            { return Tool-License }
            '^/api/bigfiles$'           { return Tool-BigFiles $query }
            '^/api/duplicates$'         { return Tool-Duplicates $query }
            '^/api/recent$'             { return Tool-Recent $query }
            '^/api/servicecheck$'       { return Tool-ServiceCheck }
            '^/api/listening$'          { return Tool-Listening }
            '^/api/vpn$'                { return Tool-Vpn }
            default                { return Err "Unknown endpoint: $path" 404 }
        }
    } catch { return Err $_.Exception.Message }
}

# ---------------------------------------------------------------- static files
$mime = @{ '.html'='text/html; charset=utf-8'; '.js'='text/javascript; charset=utf-8'; '.css'='text/css; charset=utf-8'; '.svg'='image/svg+xml'; '.json'='application/json'; '.png'='image/png'; '.ico'='image/x-icon' }
function Serve-Static ($path) {
    if ($path -eq '/' ) { $path = '/index.html' }
    $rel = $path.TrimStart('/') -replace '/', '\'
    $full = Join-Path $webDir $rel
    $fullResolved = [System.IO.Path]::GetFullPath($full)
    $inside = [System.IO.Path]::GetFullPath($webDir) + [System.IO.Path]::DirectorySeparatorChar
    if (-not $fullResolved.StartsWith($inside, [System.StringComparison]::OrdinalIgnoreCase)) { return $null }  # path traversal guard
    if (-not (Test-Path $fullResolved -PathType Leaf)) { return $null }
    $ext = [System.IO.Path]::GetExtension($fullResolved).ToLower()
    [pscustomobject]@{ Bytes = [System.IO.File]::ReadAllBytes($fullResolved); ContentType = ($mime[$ext] ?? 'application/octet-stream') }
}

# ---------------------------------------------------------------- protection
# Every start makes a new random code. Only addresses that contain it are served, so
# other web pages open in the same browser cannot call the tools.
$rand = [byte[]]::new(16)
[System.Security.Cryptography.RandomNumberGenerator]::Fill($rand)
if (-not $Token) { $Token = -join ($rand | ForEach-Object { $_.ToString('x2') }) }
# If the port is busy (for example Veagle is already open), try the next ones.
foreach ($try in $Port..($Port + 9)) {
    if ($Listener) { break }
    $candidate = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $try)
    try { $candidate.Start(); $listener = $candidate; $Port = $try; break } catch {}
}
if (-not $listener) { Write-Error "Could not open a local port near $Port."; exit 1 }
$allowedHosts   = @("127.0.0.1:$Port", "localhost:$Port")
$allowedOrigins = @($allowedHosts | ForEach-Object { "http://$_" })
$postOnly = '^/api/(ports/(kill|close)|sniff/(start|stop|clear)|language)$'

# Returns $null when the request is allowed, otherwise the reason it is refused.
function Test-Request ($r, $path) {
    # Host check stops DNS rebinding (a foreign domain name pointed at 127.0.0.1).
    if ($allowedHosts -notcontains "$($r.Headers['host'])") { return 'Bad Host header' }
    # Browsers send Origin on cross-site requests that change things.
    if ($r.Headers.ContainsKey('origin') -and $allowedOrigins -notcontains $r.Headers['origin']) { return 'Foreign origin' }
    if (-not $path.StartsWith("/$token/", [System.StringComparison]::Ordinal)) { return 'Missing or wrong code. Open the address shown in the PowerShell window.' }
    return $null
}

# ---------------------------------------------------------------- HTTP server (TcpListener, no admin needed)
function Read-HttpRequest ($stream) {
    $ms = [System.IO.MemoryStream]::new()
    $buf = [byte[]]::new(4096)
    $headerEnd = -1
    while ($headerEnd -lt 0) {
        $n = $stream.Read($buf, 0, $buf.Length)
        if ($n -le 0) { break }
        $ms.Write($buf, 0, $n)
        $arr = $ms.ToArray()
        for ($i = 3; $i -lt $arr.Length; $i++) {
            if ($arr[$i-3] -eq 13 -and $arr[$i-2] -eq 10 -and $arr[$i-1] -eq 13 -and $arr[$i] -eq 10) { $headerEnd = $i; break }
        }
        if ($ms.Length -gt 1MB) { break }
    }
    $all = $ms.ToArray()
    if ($headerEnd -lt 0) { return $null }
    $headerText = [System.Text.Encoding]::ASCII.GetString($all, 0, $headerEnd - 3)
    $lines = $headerText -split "`r`n"
    $req = $lines[0] -split ' '
    if ($req.Count -lt 2) { return $null }
    $headers = @{}
    for ($i = 1; $i -lt $lines.Count; $i++) {
        $c = $lines[$i].IndexOf(':')
        if ($c -gt 0) { $headers[$lines[$i].Substring(0,$c).Trim().ToLower()] = $lines[$i].Substring($c+1).Trim() }
    }
    $body = ''
    $clen = [int]($headers['content-length'] ?? 0)
    if ($clen -gt 0) {
        $have = $all.Length - ($headerEnd + 1)
        $bodyBytes = [System.Collections.Generic.List[byte]]::new()
        if ($have -gt 0) { $bodyBytes.AddRange([byte[]]($all[($headerEnd+1)..($all.Length-1)])) }
        while ($bodyBytes.Count -lt $clen) {
            $n = $stream.Read($buf, 0, [math]::Min($buf.Length, $clen - $bodyBytes.Count))
            if ($n -le 0) { break }
            $bodyBytes.AddRange([byte[]]($buf[0..($n-1)]))
        }
        $body = [System.Text.Encoding]::UTF8.GetString($bodyBytes.ToArray())
    }
    [pscustomobject]@{ Method = $req[0]; Target = $req[1]; Headers = $headers; Body = $body }
}

function Parse-Query ($target) {
    $q = @{}
    $i = $target.IndexOf('?')
    $path = if ($i -ge 0) { $target.Substring(0, $i) } else { $target }
    if ($i -ge 0) {
        foreach ($pair in $target.Substring($i+1).Split('&')) {
            if (-not $pair) { continue }
            $kv = $pair.Split('=', 2)
            $q[[System.Net.WebUtility]::UrlDecode($kv[0])] = if ($kv.Count -gt 1) { [System.Net.WebUtility]::UrlDecode($kv[1]) } else { '' }
        }
    }
    @{ Path = $path; Query = $q }
}

function Write-Response ($stream, $status, $statusText, $contentType, $bytes) {
    $head = "HTTP/1.1 $status $statusText`r`n" +
            "Content-Type: $contentType`r`n" +
            "Content-Length: $($bytes.Length)`r`n" +
            "Cache-Control: no-store`r`n" +
            "Referrer-Policy: same-origin`r`n" +
            "X-Frame-Options: DENY`r`n" +
            "X-Content-Type-Options: nosniff`r`n" +
            "Cross-Origin-Resource-Policy: same-origin`r`n" +
            "Connection: close`r`n`r`n"
    $hb = [System.Text.Encoding]::ASCII.GetBytes($head)
    $stream.Write($hb, 0, $hb.Length)
    if ($bytes.Length) { $stream.Write($bytes, 0, $bytes.Length) }
    $stream.Flush()
}

$url = "http://127.0.0.1:$Port/$token/"
Write-Host ""
Write-Host "  Veagle  " -ForegroundColor Black -BackgroundColor Cyan -NoNewline
Write-Host "  $url" -ForegroundColor Cyan
Write-Host "  Admin: $($script:IsAdmin)   Native helpers: $($script:NativeOk)   PowerShell $($PSVersionTable.PSVersion)"
Write-Host "  The address contains a random code that changes on every start. Do not share it." -ForegroundColor DarkGray
Write-Host "  To stop, close this window." -ForegroundColor DarkGray
Write-Host ""

if (-not $NoBrowser) { try { Start-Process $url } catch {} }
$switchLanguage = $false

while ($true) {
    $client = $listener.AcceptTcpClient()
    try {
        $client.ReceiveTimeout = 15000; $client.SendTimeout = 30000
        $stream = $client.GetStream()
        $r = Read-HttpRequest $stream
        if (-not $r) { continue }
        $pq = Parse-Query $r.Target
        $path = $pq.Path

        $refused = Test-Request $r $path
        if ($refused) {
            Write-Response $stream 403 'Forbidden' 'text/plain; charset=utf-8' ([System.Text.Encoding]::UTF8.GetBytes("403: $refused"))
            continue
        }
        $path = $path.Substring($token.Length + 1)   # strip "/<code>"

        if ($path -match $postOnly -and $r.Method -cne 'POST') {
            Write-Response $stream 405 'Method Not Allowed' 'text/plain' ([System.Text.Encoding]::UTF8.GetBytes('405'))
        } elseif ($path -ceq '/api/language') {
            $switchLanguage = Test-Path -LiteralPath $otherLanguage
            Write-Response $stream 200 'OK' 'application/json; charset=utf-8' ([System.Text.Encoding]::UTF8.GetBytes('{"ok":true}'))
        } elseif ($path.StartsWith('/api/')) {
            $body = $null
            if ($r.Body) { try { $body = $r.Body | ConvertFrom-Json } catch { $body = $null } }
            $result = Route-Api $r.Method $path $pq.Query $body
            $status = if ($result.ok) { 200 } else { [int]($result.status ?? 500) }
            $json = $result | ConvertTo-Json -Depth 8 -Compress
            Write-Response $stream $status 'OK' 'application/json; charset=utf-8' ([System.Text.Encoding]::UTF8.GetBytes($json))
        } else {
            $file = Serve-Static $path
            if ($file) { Write-Response $stream 200 'OK' $file.ContentType $file.Bytes }
            else { Write-Response $stream 404 'Not Found' 'text/plain' ([System.Text.Encoding]::UTF8.GetBytes('404')) }
        }
    } catch {
        try { Write-Response $client.GetStream() 500 'Error' 'text/plain' ([System.Text.Encoding]::UTF8.GetBytes("500: $($_.Exception.Message)")) } catch {}
    } finally {
        try { $client.Close() } catch {}
    }
    if ($switchLanguage) { & $otherLanguage -Port $Port -NoBrowser -Listener $listener -Token $token; return }
}
