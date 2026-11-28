#requires -Version 7.0
<#
    Veagle — local network & system toolkit (NirSoft-style), served as a local web app.
    Backend: PowerShell 7 over a tiny TcpListener HTTP server bound to 127.0.0.1 only.
    No external executables, no install. Some tools need Administrator (marked in the UI).

    Usage:  pwsh -File veagle.ps1            (opens http://127.0.0.1:8642/<random code>/)
            pwsh -File veagle.ps1 -Port 9000 -NoBrowser
#>
[CmdletBinding()]
param(
    [int]$Port = 8642,
    [switch]$NoBrowser
)

$ErrorActionPreference = 'Stop'
$root   = $PSScriptRoot
$webDir = Join-Path $root 'web'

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
function Tool-Ports {
    $procs = Get-ProcessMap
    $rows  = [System.Collections.Generic.List[object]]::new()

    foreach ($c in Get-NetTCPConnection -ErrorAction SilentlyContinue) {
        $p = $procs[[int]$c.OwningProcess]
        $rows.Add([pscustomobject]@{
            Protocol = 'TCP'; State = "$($c.State)"
            LocalAddress = $c.LocalAddress; LocalPort = $c.LocalPort
            RemoteAddress = $c.RemoteAddress; RemotePort = $c.RemotePort
            PID = [int]$c.OwningProcess; Process = $p.Name; Path = $p.Path
            Created = if ($c.CreationTime) { $c.CreationTime.ToString('yyyy-MM-dd HH:mm:ss') } else { $null }
        })
    }
    foreach ($u in Get-NetUDPEndpoint -ErrorAction SilentlyContinue) {
        $p = $procs[[int]$u.OwningProcess]
        $rows.Add([pscustomobject]@{
            Protocol = 'UDP'; State = ''
            LocalAddress = $u.LocalAddress; LocalPort = $u.LocalPort
            RemoteAddress = '*'; RemotePort = 0
            PID = [int]$u.OwningProcess; Process = $p.Name; Path = $p.Path
            Created = if ($u.CreationTime) { $u.CreationTime.ToString('yyyy-MM-dd HH:mm:ss') } else { $null }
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
                InstallDate = $p.InstallDate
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
            Level = "$($e.LevelDisplayName)"; Id = [int]$e.Id; Provider = $e.ProviderName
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
        Add-Row 'Microsoft Defender' 'Τελευταία ενημέρωση ορισμών' '' (Format-When $s.AntivirusSignatureLastUpdated)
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
                $rows.Add([pscustomobject]@{ Browser = $b; Profile = $prof.Name; Name = $name; Version = "$($m['version'])"; Enabled = ''; Permissions = ($perm -join ', '); Id = $ext.Name })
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
    if (-not $fullResolved.StartsWith([System.IO.Path]::GetFullPath($webDir))) { return $null }  # path traversal guard
    if (-not (Test-Path $fullResolved -PathType Leaf)) { return $null }
    $ext = [System.IO.Path]::GetExtension($fullResolved).ToLower()
    [pscustomobject]@{ Bytes = [System.IO.File]::ReadAllBytes($fullResolved); ContentType = ($mime[$ext] ?? 'application/octet-stream') }
}

# ---------------------------------------------------------------- protection
# Every start makes a new random code. Only addresses that contain it are served, so
# other web pages open in the same browser cannot call the tools.
$rand = [byte[]]::new(16)
[System.Security.Cryptography.RandomNumberGenerator]::Fill($rand)
$token = -join ($rand | ForEach-Object { $_.ToString('x2') })
# If the port is busy (for example Veagle is already open), try the next ones.
$listener = $null
foreach ($try in $Port..($Port + 9)) {
    $candidate = [System.Net.Sockets.TcpListener]::new([System.Net.IPAddress]::Loopback, $try)
    try { $candidate.Start(); $listener = $candidate; $Port = $try; break } catch {}
}
if (-not $listener) { Write-Error "Could not open a local port near $Port."; exit 1 }
$allowedHosts   = @("127.0.0.1:$Port", "localhost:$Port")
$allowedOrigins = @($allowedHosts | ForEach-Object { "http://$_" })
$postOnly = '^/api/(ports/(kill|close)|sniff/(start|stop|clear))$'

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
}
