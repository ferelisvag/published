"use strict";
/* Veagle front-end. Each tool is declared once in TOOLS; the shell renders it. */

const $ = (s, el = document) => el.querySelector(s);
const el = (tag, props = {}, kids = []) => {
  const n = Object.assign(document.createElement(tag), props);
  for (const k of [].concat(kids)) if (k != null) n.append(k.nodeType ? k : document.createTextNode(k));
  return n;
};
const api = async (path, opts) => {
  // relative to the page, so the random code in the address is kept
  const r = await fetch("." + path, opts);
  const j = await r.json().catch(() => ({ ok: false, error: "bad JSON" }));
  if (!j.ok) throw new Error(maskSecrets(j.error || ("HTTP " + r.status), CODE));
  return maskDeep(j.data, CODE);
};
const CODE = (location.pathname.match(/\/([0-9a-f]{32})\//) || [])[1];
const VERSION = ($(".foot")?.textContent.match(/Version (\d{4} \d{4})/) || [])[1] || "";
const bytes = n => {
  if (n == null) return "";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0; n = +n;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return n.toFixed(i ? 1 : 0) + " " + u[i];
};
const esc = s => (s ?? "").toString().replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

const mark = v => `<span class="${/^(OK|Open|Activated|Ready)$/.test(v) ? "pos" : /^(Problem|No licence|Offline)/.test(v) ? "neg" : /^(Attention|Notice|Grace)/.test(v) ? "warn" : ""}">${esc(v)}</span>`;
const size = v => v == null ? "" : bytes(v);

/* ------------------------------------------------------- tool definitions */
const TOOLS = [
  { group: "Network" },
  {
    id: "netdoctor", name: "veagleNetDoctor", icon: "🩻", title: "veagleNetDoctor — Why is there no internet?",
    sub: "Checks your adapter, router, internet and DNS in order and reaches a verdict",
    endpoint: "/api/netdoctor", slow: "Checking the connection… (a few seconds)",
    columns: [ { k: "Step", name: "Step" }, { k: "Result", name: "Result", render: mark }, { k: "Detail", name: "Detail", cls: "wrap" }, { k: "Advice", name: "What to do", cls: "wrap" } ]
  },
  {
    id: "trace", name: "veagleTrace", icon: "🛤️", title: "veagleTrace — Route to a server",
    sub: "Which hops the traffic passes through and where it slows down",
    inputs: [ { k: "host", type: "text", grow: 1, def: "google.com", ph: "name or address, e.g. google.com" } ],
    endpoint: q => `/api/trace?host=${encodeURIComponent(q.host || "")}`, slow: "Following the route… (up to about 1 minute)",
    columns: [ { k: "Hop", name: "Hop", num: 1 }, { k: "Address", mono: 1 }, { k: "Name" }, { k: "AvgMs", name: "ms", num: 1 }, { k: "Replies", name: "Replies" }, { k: "Note", name: "Note" } ]
  },
  {
    id: "hosts", name: "veagleHosts", icon: "🧷", title: "veagleHosts — Hosts file and proxy",
    sub: "Settings that can send your browser somewhere else",
    endpoint: "/api/hosts",
    columns: [ { k: "Kind", name: "Kind" }, { k: "Name", name: "Name" }, { k: "Value", name: "Value", mono: 1 }, { k: "Note", name: "Note", cls: "wrap" } ]
  },
  {
    id: "portcheck", name: "veaglePortCheck", icon: "🚪", title: "veaglePortCheck — Is the port answering?",
    sub: "Whether a device on your local network answers on certain ports",
    inputs: [
      { k: "host", type: "text", grow: 1, ph: "device, e.g. 192.168.1.1" },
      { k: "ports", type: "text", w: 220, def: "80, 443", ph: "ports (up to 20)" }
    ],
    endpoint: q => `/api/portcheck?host=${encodeURIComponent(q.host || "")}&ports=${encodeURIComponent(q.ports || "")}`, slow: "Trying the ports…",
    columns: [ { k: "Host", name: "Device" }, { k: "Address", mono: 1 }, { k: "Port", name: "Port", num: 1 }, { k: "Service", name: "Usually is" }, { k: "State", name: "State", render: mark } ]
  },
  {
    id: "ports", name: "veaglePorts", icon: "🔌", title: "veaglePorts — Open ports",
    sub: "TCP/UDP connections and the process that opened them",
    endpoint: "/api/ports", auto: 0,
    inputs: [{ k: "bound", type: "check", label: "Show the Bound rows too" }],
    keep: (r, q) => q.bound || r.State !== "Bound",
    columns: [
      { k: "Protocol", render: v => `<span class="pill ${v.toLowerCase()}">${v}</span>` },
      { k: "State", render: v => v ? `<span class="pill ${v === "Established" ? "est" : v === "Listen" ? "lst" : ""}">${v}</span>` : "" },
      { k: "LocalAddress", mono: 1 }, { k: "LocalPort", mono: 1, num: 1 },
      { k: "RemoteAddress", mono: 1 }, { k: "RemotePort", mono: 1, num: 1 },
      { k: "Process" }, { k: "PID", num: 1 }, { k: "Path", mono: 1 }, { k: "Created", mono: 1, render: v => esc(v || "—") }
    ],
    rowActions: [
      { label: "Kill", cls: "danger", show: r => r.PID > 4, confirm: r => `End the process ${r.Process} (PID ${r.PID})?`,
        run: async r => { await api("/api/ports/kill", { method: "POST", body: JSON.stringify({ pid: r.PID }) }); } },
      { label: "Close", show: r => r.Protocol === "TCP" && r.State === "Established",
        confirm: r => `Close the connection to ${r.RemoteAddress}:${r.RemotePort}?`,
        run: async r => { await api("/api/ports/close", { method: "POST", body: JSON.stringify({ local: r.LocalAddress, lport: r.LocalPort, remote: r.RemoteAddress, rport: r.RemotePort }) }); } }
    ]
  },
  {
    id: "ping", name: "veaglePing", icon: "📡", title: "veaglePing — Many pings at once",
    sub: "Ping many hosts at the same time",
    inputs: [
      { k: "hosts", type: "text", grow: 1, ph: "e.g. 8.8.8.8, google.com, 1.1.1.1", def: "8.8.8.8, 1.1.1.1, google.com" },
      { k: "count", type: "number", label: "Count", def: 3, min: 1, max: 10, w: 70 },
      { k: "timeout", type: "number", label: "Timeout(s)", def: 2, min: 1, max: 10, w: 80 }
    ],
    endpoint: q => `/api/ping?hosts=${encodeURIComponent(q.hosts || "")}&count=${q.count || 3}&timeout=${q.timeout || 2}`,
    manual: 1,
    columns: [
      { k: "Host" }, { k: "Address", mono: 1 },
      { k: "Status", render: v => `<span class="${v === "Reply" ? "pos" : "neg"}">${v}</span>` },
      { k: "Success", num: 1 }, { k: "Failed", num: 1 },
      { k: "LastMs", num: 1 }, { k: "AvgMs", num: 1 }, { k: "TTL", num: 1 }
    ]
  },
  {
    id: "resolve", name: "veagleResolver", icon: "🔎", title: "veagleResolver — Bulk lookup",
    sub: "Names ↔ IP, with MAC for local IPs",
    inputs: [
      { k: "items", type: "text", grow: 1, ph: "names or IPs, separated by commas", def: "google.com, github.com, 1.1.1.1" },
      { k: "mac", type: "check", label: "MAC for local IPs" }
    ],
    endpoint: q => `/api/resolve?items=${encodeURIComponent(q.items || "")}&mac=${q.mac ? "true" : "false"}`,
    manual: 1,
    columns: [{ k: "Input" }, { k: "Type" }, { k: "Resolved", mono: 1 }, { k: "MAC", mono: 1 }, { k: "Error", cls: "neg" }]
  },
  {
    id: "dns", name: "veagleDNS", icon: "📖", title: "veagleDNS — DNS records",
    sub: "A, AAAA, MX, NS, TXT, SOA, CNAME…",
    inputs: [
      { k: "names", type: "text", grow: 1, ph: "domain(s)", def: "google.com" },
      { k: "type", type: "select", label: "Type", options: ["A", "AAAA", "MX", "NS", "TXT", "SOA", "CNAME", "SRV", "PTR", "CAA"], def: "A" },
      { k: "server", type: "text", w: 150, ph: "DNS server (optional)" }
    ],
    endpoint: q => `/api/dns?names=${encodeURIComponent(q.names || "")}&type=${q.type || "A"}&server=${encodeURIComponent(q.server || "")}`,
    manual: 1,
    columns: [{ k: "Name" }, { k: "Type" }, { k: "TTL", num: 1 }, { k: "Value", mono: 1 }, { k: "Section" }]
  },
  {
    id: "route", name: "veagleRoute", icon: "🧭", title: "veagleRoute — Routing table",
    sub: "All IPv4/IPv6 routes",
    endpoint: "/api/route",
    columns: [
      { k: "Destination", mono: 1 }, { k: "NextHop", mono: 1 }, { k: "Metric", num: 1 }, { k: "IfMetric", num: 1 },
      { k: "Interface" }, { k: "IfIndex", num: 1 }, { k: "Protocol" }, { k: "Type" }, { k: "Store" }
    ]
  },
  {
    id: "adapters", name: "VeagleInfoNet", icon: "🖧", title: "VeagleInfoNet — Network adapters",
    sub: "Adapters, IP, gateways, DNS, statistics",
    endpoint: "/api/adapters",
    columns: [
      { k: "Name" }, { k: "Status", render: v => `<span class="${v === "Up" ? "pos" : "neg"}">${v}</span>` },
      { k: "IPv4", mono: 1 }, { k: "Gateway", mono: 1 }, { k: "DNS", mono: 1 }, { k: "MAC", mono: 1 },
      { k: "LinkSpeed" }, { k: "MTU", num: 1 },
      { k: "RxBytes", num: 1, render: v => bytes(v) }, { k: "TxBytes", num: 1, render: v => bytes(v) },
      { k: "Description" }
    ]
  },
  {
    id: "latency", name: "veagleLatency", icon: "⏱️", title: "veagleLatency — Delay per connection",
    sub: "Latency for every active remote IP",
    endpoint: "/api/latency", manual: 1,
    columns: [
      { k: "RemoteAddress", mono: 1 }, { k: "RemotePort", num: 1 },
      { k: "LatencyMs", num: 1, render: v => v == null ? '<span class="neg">timeout</span>' : v }, { k: "Process" }, { k: "PID", num: 1 }
    ]
  },
  {
    id: "wifi", name: "veagleWifi", icon: "📶", title: "veagleWifi — Wi-Fi networks",
    sub: "Access points around you: signal, channel, security",
    endpoint: q => `/api/wifi?scan=${q.scan ? "true" : "false"}`,
    inputs: [{ k: "scan", type: "check", label: "Active scan (~4s)" }],
    unwrap: d => d.items,
    columns: [
      { k: "Ssid", name: "SSID" }, { k: "Bssid", name: "BSSID", mono: 1 },
      { k: "Rssi", name: "RSSI", num: 1 }, { k: "Quality", name: "Signal%", num: 1, render: v => signalBar(v) },
      { k: "Band" }, { k: "Channel", num: 1 }, { k: "FrequencyMHz", name: "MHz", num: 1 },
      { k: "Phy", name: "PHY" }, { k: "Security" }, { k: "Cipher" },
      { k: "MaxBasicRate", name: "Rate", num: 1 }, { k: "Country" }, { k: "BeaconPeriod", num: 1 }
    ]
  },
  {
    id: "lan", name: "veagleLAN", icon: "🌐", title: "veagleLAN — Devices on the network",
    sub: "Scan of the /24 with ARP + ping, MAC and name",
    endpoint: "/api/lan", manual: 1, slow: "Scanning the local /24… (a few seconds)",
    columns: [{ k: "IPAddress", mono: 1 }, { k: "MAC", mono: 1 }, { k: "Vendor" }, { k: "Host" }, { k: "State" }]
  },
  {
    id: "shares", name: "veagleShares", icon: "📁", title: "veagleShares — Shared resources",
    sub: "Shares & printers of a host, including hidden ones",
    inputs: [{ k: "server", type: "text", grow: 1, ph: "host name/IP (empty = this computer)" }],
    endpoint: q => `/api/shares?server=${encodeURIComponent(q.server || "")}`, manual: 1,
    columns: [{ k: "Name" }, { k: "Type" }, { k: "Hidden", render: v => v ? "✓" : "" }, { k: "Unc", mono: 1 }, { k: "Remark" }]
  },
  {
    id: "whois", name: "veagleWhois", icon: "🏷️", title: "veagleWhois — Domain / IP info",
    sub: "Domain or IP details through RDAP",
    inputs: [{ k: "q", type: "text", grow: 1, ph: "domain or IP", def: "" }],
    endpoint: q => `/api/whois?q=${encodeURIComponent(q.q || "")}`, manual: 1, custom: renderWhois
  },
  {
    id: "wifihistory", name: "veagleWifiHistory", icon: "🕘", title: "veagleWifiHistory — Wi-Fi history",
    sub: "Connections, disconnections and failures",
    inputs: [
      { k: "days", type: "number", label: "Days", def: 30, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/wifihistory?days=${encodeURIComponent(q.days || "")}`,
    empty: "No Wi-Fi events found in this period.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Event" }, { k: "SSID" }, { k: "Reason" }, { k: "Adapter" }
    ]
  },
  { group: "System" },
  {
    id: "deviceproblems", name: "veagleDeviceProblems", icon: "⚠️", title: "veagleDeviceProblems — Devices with a problem",
    sub: "The “yellow exclamation marks” of Device Manager, explained",
    endpoint: "/api/deviceproblems", empty: "No device has a problem. 👍",
    columns: [ { k: "Name", name: "Device" }, { k: "Code", name: "Code", num: 1 }, { k: "Meaning", name: "What it means", cls: "wrap" }, { k: "Advice", name: "What to do", cls: "wrap" }, { k: "Class" }, { k: "Maker" }, { k: "Id", mono: 1 } ]
  },
  {
    id: "ram", name: "veagleRAM", icon: "🧠", title: "veagleRAM — Memory",
    sub: "How much memory you have, its type and speed, and whether more fits",
    endpoint: "/api/ram",
    columns: [ { k: "Slot", name: "Slot" }, { k: "Size", name: "Size", num: 1, render: size }, { k: "Type", name: "Type" }, { k: "Speed", name: "Runs at MT/s", num: 1 }, { k: "MaxSpeed", name: "Rated MT/s", num: 1 }, { k: "Form", name: "Form" }, { k: "Maker" }, { k: "Part", name: "Code", mono: 1 }, { k: "Note", name: "Note", cls: "wrap" } ]
  },
  {
    id: "printers", name: "veaglePrinters", icon: "🖨️", title: "veaglePrinters — Printers",
    sub: "Printers, their state and jobs that are stuck",
    endpoint: "/api/printers", empty: "No printer found.",
    columns: [ { k: "Kind", name: "Kind" }, { k: "Name", name: "Name" }, { k: "State", name: "State", render: mark }, { k: "Default", name: "Default" }, { k: "Jobs", name: "Waiting", num: 1 }, { k: "Port", name: "Port / printer", mono: 1 }, { k: "Driver", name: "Driver / user" }, { k: "Time", name: "Time", mono: 1 } ]
  },
  {
    id: "accounts", name: "veagleAccounts", icon: "👥", title: "veagleAccounts — Accounts",
    sub: "Which accounts exist on this computer and which are administrators",
    endpoint: "/api/accounts",
    columns: [ { k: "Name", name: "Account" }, { k: "FullName", name: "Name" }, { k: "Enabled", name: "Enabled" }, { k: "Admin", name: "Administrator" }, { k: "PasswordRequired", name: "Needs a password" }, { k: "LastLogon", name: "Last sign-in", mono: 1 }, { k: "Description", name: "Description", cls: "wrap" } ]
  },
  {
    id: "license", name: "veagleLicense", icon: "🪪", title: "veagleLicense — Activation",
    sub: "Whether Windows (and Office, where visible) is activated. No keys shown.",
    endpoint: "/api/license", empty: "No installed product key found.", slow: "Asking Windows…",
    columns: [ { k: "Product", name: "Product" }, { k: "Edition", name: "Version" }, { k: "State", name: "State", render: mark }, { k: "Channel", name: "Licence type" }, { k: "DaysLeft", name: "Days left", num: 1 } ]
  },
  {
    id: "process", name: "veagleProcess", icon: "⚙️", title: "veagleProcess — Processes",
    sub: "All processes with path, command line and memory",
    endpoint: "/api/process",
    columns: [
      { k: "Name" }, { k: "PID", num: 1 }, { k: "PPID", num: 1 }, { k: "Threads", num: 1 }, { k: "Handles", num: 1 },
      { k: "WorkingSet", name: "Memory", num: 1, render: v => bytes(v) }, { k: "Path", mono: 1 }, { k: "CommandLine", mono: 1 }, { k: "Created", mono: 1 }
    ],
    rowActions: [
      { label: "Kill", cls: "danger", confirm: r => `End ${r.Name} (PID ${r.PID})?`,
        run: async r => { await api("/api/ports/kill", { method: "POST", body: JSON.stringify({ pid: r.PID }) }); } }
    ]
  },
  {
    id: "services", name: "veagleServices", icon: "🧩", title: "veagleServices — Services",
    sub: "Windows services: state, start type, account",
    endpoint: "/api/services",
    columns: [
      { k: "Name" }, { k: "DisplayName" },
      { k: "State", render: v => `<span class="${v === "Running" ? "pos" : ""}">${v}</span>` },
      { k: "StartMode" }, { k: "Account", mono: 1 }, { k: "PID", num: 1 }, { k: "Path", mono: 1 }, { k: "Description" }
    ]
  },
  {
    id: "startup", name: "veagleStartup", icon: "🚀", title: "veagleStartup — Startup programs",
    sub: "Programs that start with Windows",
    endpoint: "/api/startup",
    columns: [{ k: "Name" }, { k: "Command", mono: 1 }, { k: "Location", mono: 1 }, { k: "User" }]
  },
  {
    id: "tasks", name: "veagleTasks", icon: "📅", title: "veagleTasks — Scheduled tasks",
    sub: "Task Scheduler", endpoint: "/api/tasks", slow: "Reading the tasks…",
    columns: [
      { k: "Name" }, { k: "Path", mono: 1 }, { k: "State" },
      { k: "Enabled", render: v => v ? "✓" : '<span class="neg">✗</span>' }, { k: "Author" }, { k: "Action", mono: 1 }, { k: "Description" }
    ]
  },
  {
    id: "drivers", name: "veagleDrivers", icon: "🔩", title: "veagleDrivers — Drivers",
    sub: "Device drivers currently loaded", endpoint: "/api/drivers",
    columns: [
      { k: "Name" }, { k: "DisplayName" },
      { k: "State", render: v => `<span class="${v === "Running" ? "pos" : ""}">${v}</span>` },
      { k: "StartMode" }, { k: "Type" }, { k: "Path", mono: 1 }
    ]
  },
  {
    id: "usb", name: "veagleUSB", icon: "🔌", title: "veagleUSB — USB devices",
    sub: "USB devices present now", endpoint: "/api/usb",
    columns: [
      { k: "Name" },
      { k: "Status", render: v => `<span class="${v === "OK" ? "pos" : "neg"}">${v}</span>` },
      { k: "Class" }, { k: "Manufacturer" }, { k: "InstanceId", mono: 1 }
    ]
  },
  {
    id: "installed", name: "veagleInstalled", icon: "📦", title: "veagleInstalled — Installed programs",
    sub: "Programs from the registry", endpoint: "/api/installed",
    columns: [
      { k: "DisplayName" }, { k: "DisplayVersion" }, { k: "Publisher" }, { k: "InstallDate", name: "Installation", sort: v => String(v || "").split("/").reverse().join(""), render: v => esc(v || "—") },
      { k: "EstimatedSize", name: "Size", num: 1, render: v => bytes(v) }, { k: "InstallLocation", mono: 1 }
    ]
  },
  {
    id: "events", name: "veagleEvents", icon: "📜", title: "veagleEvents — Event log",
    sub: "Event Log: System/Application/Security…",
    inputs: [
      { k: "log", type: "select", label: "Log", options: ["System", "Application", "Security", "Setup"], def: "System" },
      { k: "level", type: "select", label: "Level", options: ["All", "Critical", "Error", "Warning", "Information"], def: "All" },
      { k: "max", type: "number", label: "Max", def: 200, min: 1, max: 2000, w: 80 },
      { k: "hours", type: "number", label: "Hours", def: 24, min: 1, max: 720, w: 70 }
    ],
    endpoint: q => `/api/events?log=${q.log || "System"}&level=${q.level || "All"}&max=${q.max || 200}&hours=${q.hours || 24}`,
    manual: 1,
    unwrap: d => [].concat(d).map(r => ({ ...r, ...explainEvent(r) })),
    columns: [{ k: "TimeCreated", mono: 1 },
      { k: "Severity", name: "Severity", render: v => `<span class="${v === "Serious" ? "neg" : v === "Caution" ? "warn" : ""}">${esc(v)}</span>` },
      { k: "Explanation", name: "What it means", cls: "wrap" },
      { k: "Level" }, { k: "Id", num: 1 }, { k: "Provider" }, { k: "Message" }]
  },
  {
    id: "sysinfo", name: "veagleSystem", icon: "🖥️", title: "veagleSystem — Summary",
    sub: "State of the system and of this toolkit",
    endpoint: "/api/sysinfo", custom: renderSysinfo
  },
  {
    id: "battery", name: "veagleBattery", icon: "🔋", title: "veagleBattery — Battery",
    sub: "Battery charge and wear",
    endpoint: "/api/battery",
    empty: "No battery found (usual on a desktop computer).",
    columns: [
      { k: "Name" }, { k: "Maker" }, { k: "ChargePct", name: "Charge%", num: 1 }, { k: "WearPct", name: "Wear%", num: 1 }, { k: "DesignmWh", name: "Original mWh", num: 1 }, { k: "FullmWh", name: "Now mWh", num: 1 }, { k: "Cycles", name: "Cycles", num: 1 }
    ]
  },
  {
    id: "monitors", name: "veagleMonitors", icon: "🖵", title: "veagleMonitors — Displays",
    sub: "Model, size and year of manufacture",
    endpoint: "/api/monitors",
    columns: [
      { k: "Model" }, { k: "Maker" }, { k: "Inches", name: "Inches", num: 1 }, { k: "Year", name: "Year", num: 1 }, { k: "Week", name: "Week", num: 1 }, { k: "Serial", mono: 1 }, { k: "Active", render: v => v ? "✓" : "" }
    ]
  },
  {
    id: "security", name: "veagleSecurity", icon: "🛡️", title: "veagleSecurity — Security",
    sub: "Antivirus, firewall and Defender detections",
    endpoint: "/api/security",
    slow: "Asking Windows about its protection…",
    columns: [
      { k: "Category" }, { k: "Name" }, { k: "State", name: "State", render: v => `<span class="${v === "On" ? "pos" : v === "Off" ? "neg" : ""}">${esc(v || "—")}</span>` }, { k: "Detail", cls: "wrap", render: v => esc(v || "—") }
    ]
  },
  {
    id: "addons", name: "veagleAddons", icon: "🧱", title: "veagleAddons — Browser extensions",
    sub: "Chrome, Edge, Brave, Firefox in your own account",
    endpoint: "/api/addons",
    empty: "No extensions found.",
    columns: [
      { k: "Browser" }, { k: "Profile" }, { k: "Name" }, { k: "Version" }, { k: "Enabled", name: "Enabled" }, { k: "Permissions" }, { k: "Id", mono: 1 }
    ]
  },
  {
    id: "servicecheck", name: "veagleServiceCheck", icon: "🧐", title: "veagleServiceCheck — Service check",
    sub: "Services with full rights that run from a user folder, and paths without quotation marks",
    endpoint: "/api/servicecheck", slow: "Checking the services…",
    columns: [
      { k: "Result", name: "Result", render: v => mark(v) }, { k: "Check", name: "Check" }, { k: "Name", name: "Service" }, { k: "DisplayName" },
      { k: "Meaning", name: "What it means", cls: "wrap" }, { k: "Advice", name: "What to do", cls: "wrap" }, { k: "State" }, { k: "Account", mono: 1 }, { k: "Path", mono: 1 }
    ]
  },
  {
    id: "listening", name: "veagleListening", icon: "👂", title: "veagleListening — Ports open to other computers",
    sub: "What waits for connections from other computers too, explained",
    endpoint: "/api/listening", empty: "No port listens beyond this computer itself.",
    columns: [
      { k: "Level", name: "Assessment", render: v => `<span class="${v === "Caution" ? "warn" : ""}">${esc(v)}</span>` }, { k: "Protocol" }, { k: "Port", name: "Port", num: 1, mono: 1 },
      { k: "Meaning", name: "What it means", cls: "wrap" }, { k: "Process" }, { k: "PID", num: 1 }, { k: "Addresses", name: "Addresses", mono: 1 }, { k: "Path", mono: 1 }
    ]
  },
  {
    id: "vpn", name: "veagleVPN", icon: "🔐", title: "veagleVPN — Is the VPN connected?",
    sub: "VPN programs and connections, and whether they are connected now",
    endpoint: "/api/vpn",
    columns: [
      { k: "Kind", name: "Kind" }, { k: "Name", name: "Name" },
      { k: "State", name: "State", render: v => `<span class="${v === "Connected" ? "pos" : v === "Disconnected" ? "warn" : ""}">${esc(v || "—")}</span>` }, { k: "Detail", name: "Details", cls: "wrap" }
    ]
  },
  { group: "History & faults" },
  {
    id: "restore", name: "veagleRestore", icon: "⏪", title: "veagleRestore — Restore points",
    sub: "Which moments the system can go back to. View only. Needs Administrator.",
    admin: 1, endpoint: "/api/restore", empty: "No restore points found. System Protection may be turned off.",
    columns: [ { k: "Date", name: "When", mono: 1 }, { k: "Description", name: "Description", cls: "wrap" }, { k: "Type", name: "Trigger" }, { k: "Number", name: "Number", num: 1 } ]
  },
  {
    id: "bluescreen", name: "veagleBlueScreen", icon: "🟦", title: "veagleBlueScreen — Blue screens",
    sub: "Blue screens and sudden shutdowns from the event log",
    inputs: [
      { k: "days", type: "number", label: "Days", def: 90, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/bluescreen?days=${encodeURIComponent(q.days || "")}`,
    empty: "No blue screen or sudden shutdown in this period.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Kind" }, { k: "Code", mono: 1 }, { k: "Name", mono: 1 }, { k: "Info", mono: 1 }
    ]
  },
  {
    id: "crashes", name: "veagleCrashes", icon: "💥", title: "veagleCrashes — Program crashes",
    sub: "Programs that closed suddenly or froze",
    inputs: [
      { k: "days", type: "number", label: "Days", def: 30, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/crashes?days=${encodeURIComponent(q.days || "")}`,
    empty: "No program crashed in this period.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Kind" }, { k: "App" }, { k: "Version" }, { k: "Module" }, { k: "Code", mono: 1 }, { k: "Path", mono: 1 }
    ]
  },
  {
    id: "ontimes", name: "veagleOnTimes", icon: "⏲️", title: "veagleOnTimes — Power on and off",
    sub: "When the computer was turned on, turned off or put to sleep",
    inputs: [
      { k: "days", type: "number", label: "Days", def: 30, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/ontimes?days=${encodeURIComponent(q.days || "")}`,
    empty: "No events found in this period.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Event" }, { k: "Detail" }
    ]
  },
  {
    id: "updates", name: "veagleUpdates", icon: "🔄", title: "veagleUpdates — Windows Update history",
    sub: "What was installed and what failed",
    inputs: [
      { k: "max", type: "number", label: "Max", def: 100, min: 1, max: 500, w: 80 }
    ],
    endpoint: q => `/api/updates?max=${encodeURIComponent(q.max || "")}`,
    empty: "Windows has no update history.",
    slow: "Reading the update history…",
    columns: [
      { k: "Date", mono: 1 }, { k: "Result", render: v => `<span class="${v === "Success" ? "pos" : v === "Failed" ? "neg" : ""}">${esc(v)}</span>` }, { k: "Operation" }, { k: "KB", mono: 1 }, { k: "Title" }, { k: "Error", mono: 1 }
    ]
  },
  {
    id: "boot", name: "veagleBoot", icon: "🐢", title: "veagleBoot — Slow startup",
    sub: "How long startup took and what slowed it down",
    admin: 1,
    inputs: [
      { k: "days", type: "number", label: "Days", def: 90, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/boot?days=${encodeURIComponent(q.days || "")}`,
    empty: "No startup records found.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Kind" }, { k: "Name" }, { k: "Seconds", name: "Sec.", num: 1 }, { k: "ExtraSeconds", name: "Extra sec.", num: 1 }, { k: "Id", num: 1 }
    ]
  },
  { group: "Drives" },
  {
    id: "bigfiles", name: "veagleBigFiles", icon: "🐘", title: "veagleBigFiles — Largest files",
    sub: "The 100 largest files of a folder. Deletes nothing.",
    inputs: [ { k: "path", type: "text", grow: 1, ph: "folder (empty = your own user folder)" } ],
    endpoint: q => `/api/bigfiles?path=${encodeURIComponent(q.path || "")}`, slow: "Searching… (up to about 1 minute)", empty: "The folder has no files.",
    columns: [ { k: "Size", name: "Size", num: 1, render: size }, { k: "Name", name: "File" }, { k: "Modified", name: "Changed", mono: 1 }, { k: "Cloud", name: "Cloud" }, { k: "Path", mono: 1 } ]
  },
  {
    id: "duplicates", name: "veagleDuplicates", icon: "👯", title: "veagleDuplicates — Duplicate files",
    sub: "Files with exactly the same content. Shows them only, deletes nothing",
    inputs: [
      { k: "path", type: "text", grow: 1, ph: "folder (empty = Downloads)" },
      { k: "min", type: "number", label: "from MB", def: 1, min: 0, w: 80 }
    ],
    endpoint: q => `/api/duplicates?path=${encodeURIComponent(q.path || "")}&min=${encodeURIComponent(q.min ?? "")}`, slow: "Comparing files… (up to about 2 minutes)", empty: "No duplicate files found.",
    columns: [ { k: "Group", name: "Group", num: 1 }, { k: "Copies", name: "Copies", num: 1 }, { k: "Size", name: "Size", num: 1, render: size }, { k: "Name", name: "File" }, { k: "Modified", name: "Changed", mono: 1 }, { k: "Path", mono: 1 } ]
  },
  {
    id: "recent", name: "veagleRecent", icon: "🆕", title: "veagleRecent — What changed recently",
    sub: "New and changed files of a folder",
    inputs: [
      { k: "path", type: "text", grow: 1, ph: "folder (empty = your own user folder)" },
      { k: "days", type: "number", label: "days", def: 7, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/recent?path=${encodeURIComponent(q.path || "")}&days=${encodeURIComponent(q.days || 7)}`, slow: "Searching… (up to about 1 minute)", empty: "Nothing changed in this period.",
    columns: [ { k: "Time", name: "When", mono: 1 }, { k: "Kind", name: "What happened" }, { k: "Name", name: "File" }, { k: "Size", name: "Size", num: 1, render: size }, { k: "Path", mono: 1 } ]
  },
  {
    id: "drives", name: "veagleDrives", icon: "💽", title: "veagleDrives — Volumes",
    sub: "Drives/volumes, space and health", endpoint: "/api/drives",
    columns: [
      { k: "Drive" }, { k: "Label" }, { k: "FS" }, { k: "Type" },
      { k: "Health", render: v => `<span class="${v === "Healthy" ? "pos" : "neg"}">${v}</span>` },
      { k: "Size", num: 1, render: v => bytes(v) }, { k: "Free", num: 1, render: v => bytes(v) },
      { k: "UsedPct", name: "Used%", num: 1, render: v => signalBar(v, true) }
    ]
  },
  {
    id: "diskhealth", name: "veagleDiskHealth", icon: "🩺", title: "veagleDiskHealth — Drive health",
    sub: "Health, temperature and wear, where Windows provides them",
    endpoint: "/api/diskhealth",
    columns: [
      { k: "Name" }, { k: "Media" }, { k: "Bus" }, { k: "Size", num: 1, render: v => bytes(v) }, { k: "Health", render: v => `<span class="${v === "Healthy" ? "pos" : "neg"}">${esc(v)}</span>` }, { k: "Status" }, { k: "TempC", name: "°C", num: 1 }, { k: "WearPct", name: "Wear%", num: 1 }, { k: "PowerOnHours", name: "Hours in use", num: 1 }, { k: "ReadErrors", name: "Read errors", num: 1 }, { k: "Note" }
    ]
  },
  {
    id: "folders", name: "veagleFolders", icon: "🗂️", title: "veagleFolders — Folder sizes",
    sub: "Which folders take up the space",
    inputs: [
      { k: "path", type: "text", grow: 1, ph: "folder, e.g. C:\\Users (empty = your own user folder)" }
    ],
    endpoint: q => `/api/folders?path=${encodeURIComponent(q.path || "")}`,
    slow: "Measuring folders… (up to about 1 minute)",
    columns: [
      { k: "Folder" }, { k: "Size", name: "Size", num: 1, render: v => v == null ? "" : bytes(v) }, { k: "Files", name: "Files", num: 1 }, { k: "Note" }, { k: "Path", mono: 1 }
    ]
  },
  {
    id: "hash", name: "veagleHash", icon: "#️⃣", title: "veagleHash — File fingerprint",
    sub: "SHA256, SHA1, MD5 to check that a file downloaded correctly",
    inputs: [
      { k: "path", type: "text", grow: 1, ph: "path of a file or folder" },
      { k: "expect", type: "text", w: 220, ph: "expected (optional)" }
    ],
    endpoint: q => `/api/hash?path=${encodeURIComponent(q.path || "")}&expect=${encodeURIComponent(q.expect || "")}`,
    empty: "The folder has no files.",
    slow: "Calculating…",
    columns: [
      { k: "File" }, { k: "Size", num: 1, render: v => bytes(v) }, { k: "Match", name: "Comparison", render: v => `<span class="${v === "SAME" ? "pos" : "neg"}">${esc(v)}</span>` }, { k: "SHA256", mono: 1 }, { k: "SHA1", mono: 1 }, { k: "MD5", mono: 1 }, { k: "Note" }, { k: "Path", mono: 1 }
    ]
  },
  { group: "Packet capture" },
  {
    id: "sniff", name: "VeagleSniff", icon: "🛰️", title: "VeagleSniff — Sniffer",
    sub: "Captures IP packets: conversations, statistics, DNS, HTTP. Needs Administrator.",
    admin: 1, custom: renderSniffer
  }
];

/* ------------------------------------------------------- shell state */
let CUR = null, DATA = [], SORT = { k: null, dir: 1 }, FILTER = "", TIMER = null, SELID = null;

function signalBar(q, highIsBad) {
  q = +q || 0;
  const score = highIsBad ? 100 - q : q;
  const c = score > 66 ? "var(--ok)" : score > 10 ? "var(--warn)" : "var(--err)";
  return `<span style="display:inline-block;width:46px;height:7px;background:var(--border);border-radius:4px;overflow:hidden;vertical-align:middle;margin-right:6px"><span style="display:block;height:100%;width:${q}%;background:${c}"></span></span>${q}`;
}


const HELP = {
  "wifihistory": "When the computer connected to or disconnected from Wi-Fi networks.",
  "battery": "How worn the laptop battery is. 20% wear means it now holds 80% of what it did when new.",
  "monitors": "Which displays you have and when they were made.",
  "security": "Whether the antivirus and the firewall are on, and what Defender has found.",
  "addons": "The extensions of your browsers, whether they are enabled and what permissions they have. To know if one is enabled, it reads the settings file of the browser. It does not read history, cookies or passwords.",
  "bluescreen": "When the computer showed a blue screen or shut down suddenly. The code helps a technician.",
  "crashes": "Which programs closed by themselves or froze, and when.",
  "ontimes": "When the computer was turned on and off. With Windows fast startup, some shutdowns look like sleep or are missing.",
  "updates": "Windows updates. It does not look for new ones and does not install any.",
  "boot": "How many seconds startup took and which programs or drivers slowed it down. Needs administrator rights.",
  "diskhealth": "Whether the drives report that they are healthy. Temperature and wear need administrator rights, and not every drive provides them.",
  "folders": "Shows how much space each subfolder takes. Deletes nothing.",
  "hash": "If the page you downloaded from shows a SHA256 number, paste it into “expected”. Path: right click the file → “Copy as path”. For a folder it shows its first 50 files.",
  "ports": "Which programs have open connections. Kill closes the program, Close only the connection (needs administrator rights). The “Bound” rows are technical and usually repeat connections already shown, so they are hidden. Tick the box if you want them. “(connection closing)” is a connection that has just ended.",
  "servicecheck": "Two security checks on services: (1) does one run with full rights from a folder that ordinary users can change? (2) does one have a path with spaces and no quotation marks? The second is confirmed in the registry. View only.",
  "listening": "A port that “listens” is a door waiting for connections. Here you see the ones that are not just for this computer itself. It does not mean that anyone on the internet can reach them: the firewall and the router stand in between. View only.",
  "vpn": "Handy when something from work does not open: see whether the VPN is connected. The state comes from the network adapters, so confirm it inside the program too. It does not connect or disconnect anything.",
  "ping": "Checks whether computers or websites answer. Type addresses separated by commas.",
  "resolve": "Finds the IP of a name, or the name of an IP.",
  "dns": "Shows the DNS records of a domain. Type for example google.com.",
  "route": "Shows which way the traffic of your computer goes.",
  "adapters": "Your network adapters: IP, gateway, DNS.",
  "latency": "How fast each address your computer is talking to now answers (it sends one ping to each). It may take a while.",
  "wifi": "The Wi-Fi networks around you. Tick “Active scan” for fresh results.",
  "lan": "Which devices are on your local network. Use it only on your own network.",
  "shares": "Shared folders and printers. Leave empty for your own computer.",
  "whois": "Who owns a domain or an IP. What you type is sent to rdap.org.",
  "process": "The programs running now. Do not close something you do not know. Passwords and keys inside the command line are shown as ***.",
  "services": "Windows services. View only.",
  "startup": "What starts by itself together with Windows. View only.",
  "tasks": "Scheduled tasks. View only.",
  "drivers": "System drivers. View only.",
  "usb": "The connected USB devices.",
  "installed": "The installed programs. View only.",
  "events": "The Windows event log, with a plain explanation and a severity for common messages. The explanation is a hint, not a diagnosis. The Security log needs administrator rights.",
  "sysinfo": "A few facts about your computer and about Veagle.",
  "drives": "How much space is left on each drive."
};
Object.assign(HELP, {
  netdoctor: "The first tool to try when you have no internet. To check, it sends a ping to your router, to 1.1.1.1 and to 8.8.8.8, and opens a small Microsoft test page. It changes nothing.",
  trace: "Type an address. You see the hops in between and the time to each one. If some do not answer but the next ones do, that is normal.",
  hosts: "Malicious programs sometimes change these settings. Entries here do not mean there is a problem by themselves. View only.",
  portcheck: "For example for a printer: the address of the printer and ports 9100, 631. Works only for devices on your local network. Use it only on your own network.",
  deviceproblems: "If something does not work (sound, camera, Wi-Fi, USB), look here first. View only.",
  ram: "Useful before you buy memory. Check the manual of the computer for how much it takes: on some laptops the memory is soldered.",
  printers: "If nothing prints, see whether there are jobs waiting. This tool does not delete them.",
  accounts: "If you see an account or an administrator you do not know, ask a technician. It does not read passwords.",
  license: "It does not show or send keys. It may take a few seconds.",
  restore: "The list of restore points. It does not restore anything. Needs administrator rights.",
  bigfiles: "To find what is filling the drive. Before you delete something, make sure you know what it is.",
  duplicates: "Shows files that exist more than once. Start with Downloads or Pictures. Files that are only in the cloud are skipped. Do not delete files from program folders or Windows folders.",
  recent: "Useful when “something changed” or you cannot find a file. The AppData folder (internal program files) is skipped."
});

function helpBox(t) {
  return `<div class="msg"><p>${HELP[t.id] || ""}</p><p>Press <b>▶ Run</b>. Nothing runs before you press it.</p></div>`;
}
const PROBLEMS = [
  { icon: "🌐", title: "I have no internet", tools: ["netdoctor", "adapters", "ping", "dns", "vpn", "hosts", "wifihistory"] },
  { icon: "🐌", title: "The internet is slow", tools: ["netdoctor", "wifi", "latency", "trace", "ports"] },
  { icon: "🐢", title: "The computer is slow", tools: ["process", "startup", "boot", "drives", "diskhealth", "ram"] },
  { icon: "🟦", title: "Blue screen or it shuts down by itself", tools: ["bluescreen", "ontimes", "deviceproblems", "diskhealth", "updates", "events"] },
  { icon: "💥", title: "A program closes or freezes", tools: ["crashes", "updates", "events", "restore"] },
  { icon: "💾", title: "The drive is full", tools: ["drives", "folders", "bigfiles", "duplicates", "installed"] },
  { icon: "🔌", title: "A device does not work", tools: ["deviceproblems", "usb", "drivers", "updates"] },
  { icon: "🖨️", title: "It does not print", tools: ["printers", "deviceproblems", "portcheck", "services"] },
  { icon: "🕵️", title: "Something suspicious is going on", tools: ["security", "startup", "tasks", "servicecheck", "listening", "addons", "hosts", "ports", "accounts", "recent"] },
  { icon: "🔍", title: "What computer do I have?", tools: ["sysinfo", "ram", "monitors", "battery", "diskhealth", "license"] }
];
function openScreen(id, title, sub) {
  if (TIMER) { clearInterval(TIMER); TIMER = null; }
  CUR = null; DATA = [];
  $("#detail").style.display = "none";
  $("#toolbar").innerHTML = "";
  $("#title").textContent = title;
  $("#subtitle").textContent = sub;
  document.querySelectorAll(".navitem").forEach(n => n.classList.toggle("active", n.dataset.screen === id));
}
function welcome() {
  openScreen("home", "Veagle", "Local toolkit for your network and system");
  const c = $("#content");
  c.innerHTML = `<div class="home"><h2>Welcome. What is the problem?</h2>
    <p class="hint">Press a box to see which tools to open and in what order. Or pick a tool directly on the left.</p>
    <div class="cards" id="problems"></div>
    <p class="hint">When you finish, close the black window. Tools marked <b>admin</b> need the VEAGLE-Admin file.</p></div>`;
  for (const p of PROBLEMS) $("#problems").append(el("button", { className: "card", onclick: () => showProblem(p) }, [
    el("span", { className: "big", textContent: p.icon }), el("span", { textContent: p.title })
  ]));
}
function showProblem(p) {
  openScreen("home", p.title, "Open the tools in order, from top to bottom");
  const c = $("#content");
  c.innerHTML = `<div class="home"><div id="steps"></div>
    <p class="hint">In each tool press <b>▶ Run</b> and then <b>➕ Add to report</b>, if you want to send the result to a technician.</p></div>`;
  $("#toolbar").append(el("button", { className: "ghost", textContent: "← Back", onclick: welcome }));
  p.tools.forEach((id, i) => {
    const t = TOOLS.find(x => x.id === id);
    $("#steps").append(el("button", { className: "step", onclick: () => selectTool(id) }, [
      el("b", { textContent: `${i + 1}. ${t.icon} ${t.name}${t.admin ? " (admin)" : ""}` }),
      el("span", { textContent: HELP[id] || t.sub })
    ]));
  });
}


const REPORT = new Map();
let REPORT_NOTE = "";
const REPORT_MAX = 1000;
const plain = html => new DOMParser().parseFromString(String(html), "text/html").body.textContent;
function reportCount() {
  const n = $("#repcount"); if (n) n.textContent = REPORT.size ? ` (${REPORT.size})` : "";
}
function addToReport(tool, columns, rows) {
  REPORT.set(tool.id, { id: tool.id, title: tool.title, when: new Date().toLocaleString("en-GB"), columns, data: rows.slice() });
  reportCount();
}
function reportButton(onClick) {
  const b = el("button", { className: "ghost", id: "addrep", textContent: "➕ Add to report" });
  b.onclick = () => { if (onClick()) b.textContent = "✓ Added to the report"; };
  return b;
}
function showReport() {
  openScreen("report", "Report for a technician", "Collect results and save them in one file");
  const c = $("#content");
  c.innerHTML = `<div class="home"><ol class="hint"><li>Open a tool and press <b>▶ Run</b>.</li><li>Press <b>➕ Add to report</b>.</li><li>Come back here and press <b>Save report</b>.</li></ol>
    <label class="hint" for="repnote">Describe the problem in your own words (optional):</label><textarea id="repnote" rows="4"></textarea><div id="replist"></div>
    <p class="banner warn">The report contains details of your computer (see the warning before saving, which also offers an anonymous export). Send it only to someone you trust. It is never sent anywhere automatically, and it is lost if you close the page.</p></div>`;
  const note = $("#repnote"); note.value = REPORT_NOTE; note.oninput = () => { REPORT_NOTE = note.value; };
  const list = $("#replist");
  if (!REPORT.size) list.append(el("p", { className: "hint", textContent: "The report is empty." }));
  for (const [id, s] of REPORT) list.append(el("div", { className: "repitem" }, [
    el("span", { textContent: `${s.title} · ${s.data.length} rows · ${s.when}` }),
    el("button", { className: "rowbtn", textContent: "Remove", onclick: () => { REPORT.delete(id); reportCount(); showReport(); } })
  ]));
  $("#toolbar").append(el("button", { id: "repsave", textContent: "💾 Save report", disabled: !REPORT.size, onclick: saveReport }));
}
const cell = (c, r) => c.render ? plain(c.render(r[c.k], r)) : String(r[c.k] ?? "");
function reportHtml(anon) {
  const h = s => String(s ?? "").replace(/[&<>"]/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[ch]));
  const sections = [...REPORT.values()].map(s => ({ ...s, data: anon ? s.data.map(r => anon.row(r, s.id)) : s.data }));
  const found = { warn: [], ok: [], info: [] };
  for (const s of sections) for (const [kind, text] of judge(s.id, s.data)) found[kind].push([s, anon ? anon.text(text) : text]);
  const group = (kind, title) => found[kind].length ? `<h3 class="${kind}">${title}</h3><ul>${found[kind].map(([s, t]) => `<li><a href="#s-${h(s.id)}">${h(s.title.split(" — ").pop().replace(/\?$/, ""))}</a>: ${h(t)}</li>`).join("")}</ul>` : "";
  const summary = `<div class="sum"><h2>Summary</h2>${group("warn", "⚠ Needs attention")}${found.warn.length ? "" : "<p>Nothing that needs attention was found in the sections that are assessed.</p>"}${group("ok", "✓ Looks normal")}${group("info", "ℹ For information")}
<p class="m">The summary follows simple rules and uses only what was added to the report. It is not a diagnosis: anything that was not checked does not appear here.</p></div>`;
  const parts = sections.map(s => {
    const shown = s.data.slice(0, REPORT_MAX);
    return `<h2 id="s-${h(s.id)}">${h(s.title)}</h2><p class="m">${h(s.when)} · ${s.data.length} rows${s.data.length > shown.length ? ` (showing the first ${shown.length})` : ""}</p>` +
      (shown.length ? `<div class="w"><table><tr>${s.columns.map(c => `<th>${h(c.name || c.k)}</th>`).join("")}</tr>${shown.map(r => `<tr>${s.columns.map(c => `<td>${h(cell(c, r))}</td>`).join("")}</tr>`).join("")}</table></div>` : "<p>No rows.</p>");
  });
  const note = anon ? anon.text(REPORT_NOTE.trim()) : REPORT_NOTE.trim();
  return `<!doctype html><html lang="en"><head><meta charset="utf-8"><meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'"><title>Veagle Toolkit report</title>
<style>body{font:14px/1.5 "Segoe UI",system-ui,sans-serif;color:#111;margin:24px}h1{border-bottom:3px solid #c8102e;padding-bottom:6px}h2{font-size:16px;margin:26px 0 2px}h3{font-size:14px;margin:12px 0 2px}h3.warn{color:#a50d25}h3.ok{color:#116329}.sum{border:1px solid #ccc;border-radius:8px;padding:0 16px 6px}.sum h2{margin-top:12px}.sum ul{margin:4px 0}.m{color:#666;margin:6px 0;font-size:12px}.w{overflow-x:auto}table{border-collapse:collapse;font-size:12px}th,td{border:1px solid #ccc;padding:4px 7px;text-align:left;vertical-align:top;overflow-wrap:anywhere}th{background:#eee}pre{white-space:pre-wrap;font:inherit;background:#f6f6f6;padding:10px}footer{margin-top:30px;color:#666;font-size:12px}</style></head><body>
<h1>Veagle Toolkit report</h1><p class="m">${h(new Date().toLocaleString("en-GB"))} · Veagle Toolkit, version ${h(VERSION)}${anon ? " · Anonymous export" : ""}</p>${note ? `<h2>The problem</h2><pre>${h(note)}</pre>` : ""}${summary}${parts.join("")}
<footer>Made with Veagle Toolkit ${h(VERSION)} · <a href="https://ferelis.gr">ferelis.gr</a></footer></body></html>`;
}


function download(text, mime, name) {
  const a = el("a", { href: URL.createObjectURL(new Blob([text], { type: mime })), download: name });
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

function askExport(save) {
  const box = el("input", { type: "checkbox", id: "anon" });
  const ok = el("button", { id: "expok", textContent: "💾 Save" });
  const err = el("p", { className: "neg" });
  const d = el("dialog", { id: "expdlg" });
  d.innerHTML = `<h2>Before you save</h2>
    <p>The file may contain <b>user name and computer name, internal IP addresses, MAC, file paths, programs and browser extensions</b>. Send it only to someone you trust.</p>
    <p class="hint">Passwords and keys that are recognised are already shown as ***.</p>`;
  const more = el("div", {});
  more.innerHTML = `<p class="hint">Anonymous export replaces user and computer names, local IPs, IPv6, MAC, Wi-Fi names, email, serial numbers and the Windows VPN connections with labels such as &lt;user-1&gt;. It does <b>not</b> hide the names of programs, extensions, files and folders. It may miss something: open the file and have a look before you send it.</p>`;
  d.append(el("label", { className: "check" }, [box, " Anonymous export (optional)"]), more, err,
    el("div", { className: "dlgbtns" }, [el("button", { className: "ghost", id: "expcancel", textContent: "Cancel", onclick: () => d.close() }), ok]));
  d.onclose = () => d.remove();
  ok.onclick = async () => {
    ok.disabled = true; err.textContent = "";
    let anon = null;
    if (box.checked) {
      try {
        const info = await api("/api/sysinfo");
        anon = makeAnonymizer({ host: info.Host, user: info.User });
      } catch (e) { err.textContent = "Could not anonymise: " + e.message; ok.disabled = false; return; }
    }
    save(anon); d.close();
  };
  document.body.append(d); d.showModal();
}
function saveReport() {
  askExport(anon => {
    if (anon) for (const s of REPORT.values()) s.data.forEach(r => anon.scan(r, s.id));
    download(reportHtml(anon), "text/html", `veagle-report-${new Date().toISOString().slice(0, 10)}.html`);
  });
}
window.addEventListener("beforeunload", e => { if (REPORT.size) e.preventDefault(); });

/* ------------------------------------------------------- nav */
function buildNav() {
  const nav = $("#toolnav");
  const screen = (id, icon, text, go, extra) => {
    const item = el("div", { className: "navitem", onclick: go }, [el("span", { className: "ic", textContent: icon }), el("span", { textContent: text })]);
    if (extra) item.append(extra);
    item.dataset.screen = id; nav.append(item);
  };
  screen("home", "🏠", "Home", welcome);
  screen("report", "📄", "Report", showReport, el("span", { id: "repcount" }));
  for (const t of TOOLS) {
    if (t.group) { nav.append(el("div", { className: "navgroup", textContent: t.group })); continue; }
    const item = el("div", { className: "navitem", onclick: () => selectTool(t.id) }, [
      el("span", { className: "ic", textContent: t.icon }),
      el("span", { textContent: t.name })
    ]);
    if (t.admin) item.append(el("span", { className: "adm", textContent: "admin" }));
    item.dataset.id = t.id;
    nav.append(item);
  }
}

function selectTool(id) {
  if (TIMER) { clearInterval(TIMER); TIMER = null; }
  CUR = TOOLS.find(t => t.id === id);
  DATA = []; SORT = { k: null, dir: 1 }; FILTER = ""; SELID = null;
  $("#detail").style.display = "none";
  document.querySelectorAll(".navitem").forEach(n => n.classList.toggle("active", n.dataset.id === id));
  $("#title").textContent = CUR.title;
  $("#subtitle").textContent = CUR.sub;
  buildToolbar();
  if (CUR.id === "sysinfo") {
    $("#toolbar").innerHTML = "";
    $("#toolbar").append(el("button", { textContent: "▶ Run", onclick: () => renderSysinfo($("#content")) }));
    $("#content").innerHTML = helpBox(CUR); return;
  }
  if (CUR.custom) { CUR.custom($("#content")); return; }
  $("#content").innerHTML = helpBox(CUR);
  location.hash = id;
}

/* ------------------------------------------------------- toolbar */
function qget() {
  const q = {};
  document.querySelectorAll("[data-inp]").forEach(i => { q[i.dataset.inp] = i.type === "checkbox" ? i.checked : i.value; });
  return q;
}
function buildToolbar() {
  const tb = $("#toolbar"); tb.innerHTML = "";
  if (CUR.custom && CUR.id !== "whois" && CUR.id !== "sysinfo") return;  // custom tools draw their own
  (CUR.inputs || []).forEach(inp => {
    if (inp.label && inp.type !== "check") tb.append(el("label", { textContent: inp.label }));
    let node;
    if (inp.type === "select") {
      node = el("select"); inp.options.forEach(o => node.append(el("option", { value: o, textContent: o })));
      node.value = inp.def || inp.options[0];
    } else if (inp.type === "check") {
      const wrap = el("label", { style: "display:flex;gap:6px;align-items:center;cursor:pointer" });
      node = el("input", { type: "checkbox", checked: !!inp.def });
      wrap.append(node, inp.label); tb.append(wrap);
      if (CUR.keep) node.onchange = () => { if (DATA.length) renderTable(); };
    } else {
      node = el("input", { type: inp.type, value: inp.def ?? "", placeholder: inp.ph || "" });
      if (inp.grow) node.className = "grow";
      if (inp.w) node.style.width = inp.w + "px";
      if (inp.min != null) node.min = inp.min; if (inp.max != null) node.max = inp.max;
      node.onkeydown = e => { if (e.key === "Enter") refresh(); };
    }
    node.dataset.inp = inp.k;
    if (inp.type !== "check") tb.append(node);
  });
  if (CUR.endpoint) {
    tb.append(el("button", { textContent: "▶ Run", onclick: () => refresh() }));
    tb.append(el("span", { className: "spacer" }));
    tb.append(el("input", { id: "filter", placeholder: "filter…", oninput: e => { FILTER = e.target.value.toLowerCase(); renderTable(); } }));
    tb.append(el("span", { className: "count", id: "count" }));
    tb.append(el("button", { className: "ghost", textContent: "CSV", onclick: () => exportData("csv") }));
    tb.append(el("button", { className: "ghost", textContent: "JSON", onclick: () => exportData("json") }));
    const add = reportButton(() => { addToReport(CUR, CUR.columns, sortedFiltered()); return true; });
    add.hidden = true; tb.append(add);
  }
}

/* ------------------------------------------------------- fetch + table */
async function refresh() {
  if (!CUR || !CUR.endpoint) return;
  const tool = CUR, q = qget();
  const url = typeof CUR.endpoint === "function" ? CUR.endpoint(q) : CUR.endpoint;
  $("#content").innerHTML = `<div class="msg"><span class="spin"></span>${CUR.slow || "Loading…"}</div>`;
  const add = $("#addrep"); if (add) add.hidden = true;
  try {
    let d = await api(url);
    if (tool !== CUR) return;
    if (CUR.unwrap) d = CUR.unwrap(d);
    DATA = Array.isArray(d) ? d : [d];
    renderTable();
    const add = $("#addrep");
    if (add) { add.hidden = false; add.textContent = "➕ Add to report"; }
  } catch (e) {
    if (tool !== CUR) return;
    $("#content").innerHTML = `<div class="msg err">⚠ ${esc(e.message)}</div>`;
    $("#count") && ($("#count").textContent = "");
  }
}

function sortedFiltered() {
  let rows = DATA;
  if (CUR.keep) { const q = qget(); rows = rows.filter(r => CUR.keep(r, q)); }
  if (FILTER) rows = rows.filter(r => CUR.columns.some(c => (r[c.k] ?? "").toString().toLowerCase().includes(FILTER)));
  if (SORT.k) {
    const col = CUR.columns.find(c => c.k === SORT.k);
    rows = [...rows].sort((a, b) => {
      let x = a[SORT.k], y = b[SORT.k];
      if (col && col.sort) { x = col.sort(x); y = col.sort(y); }
      if (col && col.num) { x = +x || -Infinity; y = +y || -Infinity; return (x - y) * SORT.dir; }
      return ("" + (x ?? "")).localeCompare("" + (y ?? ""), "en", { numeric: true }) * SORT.dir;
    });
  }
  return rows;
}

function renderTable() {
  if (!CUR.columns) return;
  const rows = sortedFiltered();
  const cnt = $("#count"); if (cnt) cnt.textContent = `${rows.length} / ${DATA.length} rows`;
  if (!DATA.length) { $("#content").innerHTML = `<div class="msg">${esc(CUR.empty || "No rows.")}</div>`; return; }
  const hasAct = CUR.rowActions && CUR.rowActions.length;
  const thead = `<thead><tr>${CUR.columns.map(c =>
    `<th data-k="${c.k}">${esc(c.name || c.k)} <span class="arr">${SORT.k === c.k ? (SORT.dir > 0 ? "▲" : "▼") : ""}</span></th>`).join("")}${hasAct ? "<th></th>" : ""}</tr></thead>`;
  const body = rows.map((r, i) => {
    const tds = CUR.columns.map(c => {
      const raw = r[c.k];
      const html = c.render ? c.render(raw, r) : esc(raw);
      return `<td class="${c.mono ? "mono" : ""} ${c.cls || ""}">${html}</td>`;
    }).join("");
    let act = "";
    if (hasAct) act = "<td>" + CUR.rowActions.filter(a => !a.show || a.show(r)).map((a, ai) =>
      `<button class="rowbtn ${a.cls || ""}" data-row="${i}" data-act="${ai}">${a.label}</button>`).join(" ") + "</td>";
    return `<tr data-row="${i}">${tds}${act}</tr>`;
  }).join("");
  const c = $("#content");
  c.innerHTML = `<table>${thead}<tbody>${body}</tbody></table>`;
  c.querySelectorAll("th[data-k]").forEach(th => th.onclick = () => {
    const k = th.dataset.k; SORT = { k, dir: SORT.k === k ? -SORT.dir : 1 }; renderTable();
  });
  c.querySelectorAll(".rowbtn").forEach(b => b.onclick = async ev => {
    ev.stopPropagation();
    const r = rows[+b.dataset.row], a = CUR.rowActions[+b.dataset.act];
    if (a.confirm && !confirm(a.confirm(r))) return;
    b.disabled = true;
    try { await a.run(r); setTimeout(refresh, 400); }
    catch (e) { alert("⚠ " + e.message); b.disabled = false; }
  });
}

/* ------------------------------------------------------- export */
function exportData(fmt) {
  const rows = sortedFiltered();
  if (!rows.length) return;
  const id = CUR.id, columns = CUR.columns;
  askExport(anon => {
    let out = rows;
    if (anon) { rows.forEach(r => anon.scan(r, id)); out = rows.map(r => anon.row(r, id)); }
    if (fmt === "json") return download(JSON.stringify(out, null, 2), "application/json", `${id}-${Date.now()}.json`);
    const cols = columns.map(c => c.k);
    const q = s => `"${("" + (s ?? "")).replace(/"/g, '""')}"`;

    const safe = v => typeof v === "string" && /^[=+\-@]/.test(v) ? "'" + v : v;
    download("\ufeff" + [cols.join(","), ...out.map(r => cols.map(c => q(safe(r[c]))).join(",")), q(`Made with Veagle Toolkit ${VERSION} · ferelis.gr`)].join("\r\n"), "text/csv", `${id}-${Date.now()}.csv`);
  });
}

/* ------------------------------------------------------- custom: whois */
async function renderWhois(c) {
  const tb = $("#toolbar"); tb.innerHTML = "";
  const inp = el("input", { className: "grow", placeholder: "domain or IP", value: "" });
  inp.dataset.inp = "q"; inp.onkeydown = e => { if (e.key === "Enter") go(); };
  tb.append(inp, el("button", { textContent: "▶ Search", onclick: () => go() }));
  c.innerHTML = `<div class="msg">Type a domain or an IP and press Search.</div>`;
  async function go() {
    c.innerHTML = `<div class="msg"><span class="spin"></span>RDAP…</div>`;
    try {
      const d = await api(`/api/whois?q=${encodeURIComponent(inp.value)}`);
      const kv = [];
      const add = (k, v) => { if (v != null && v !== "") kv.push(`<div>${esc(k)}</div><div class="mono">${esc(v)}</div>`); };
      add("Type", d.type); add("Handle", d.handle); add("Name", d.name); add("Country", d.country);
      add("Range", d.startAddress ? `${d.startAddress} – ${d.endAddress}` : null);
      add("Status", d.status);
      (d.events || []).forEach(e => add(e.action, e.date));
      (d.entities || []).forEach(e => add("Entity (" + e.roles + ")", e.name || e.handle));
      if (d.nameservers && d.nameservers.length) add("Nameservers", d.nameservers.join(", "));
      c.innerHTML = `<div class="pad"><div class="kv">${kv.join("")}</div></div>`;
    } catch (e) { c.innerHTML = `<div class="msg err">⚠ ${esc(e.message)}</div>`; }
  }
}

/* ------------------------------------------------------- custom: sysinfo */
async function renderSysinfo(c) {
  c.innerHTML = `<div class="msg"><span class="spin"></span></div>`;
  try {
    const d = await api("/api/sysinfo");
    if (!CUR || CUR.id !== "sysinfo") return;
    const kv = Object.entries(d).map(([k, v]) =>
      `<div>${esc(k)}</div><div class="mono">${v === true ? "✓ yes" : v === false ? "✗ no" : esc(v)}</div>`).join("");
    let warn = "";
    if (!d.Admin) warn += `<div class="banner warn">You are running without Administrator. veagleShares/VeagleSniff and closing connections/processes may be limited.</div>`;
    if (!d.NativeHelpers) warn += `<div class="banner warn">The native helpers did not load: Wi-Fi, shares and sniffer are off.</div>`;
    c.innerHTML = warn + `<div class="pad"><div class="kv">${kv}</div></div>`;
    if (!$("#addrep")) $("#toolbar").append(reportButton(() => {
      addToReport({ id: "sysinfo", title: "veagleSystem — Summary" }, [{ k: "k", name: "Item" }, { k: "v", name: "Value" }],
        Object.entries(d).map(([k, v]) => ({ k, v }))); return true;
    }));
  } catch (e) { c.innerHTML = `<div class="msg err">⚠ ${esc(e.message)}</div>`; }
}

/* ------------------------------------------------------- custom: sniffer */
let SNIFF_VIEW = "conversations", SNIFF_TIMER = null, SNIFF_DATA = [];
const SNIFF_COLS = {
  conversations: [
    { k: "Protocol", render: v => `<span class="pill ${(v || "").toLowerCase()}">${v}</span>` },
    { k: "AddrA", mono: 1 }, { k: "PortA", num: 1 }, { k: "AddrB", mono: 1 }, { k: "PortB", num: 1 },
    { k: "Packets", num: 1 }, { k: "Bytes", num: 1, render: v => bytes(v) },
    { k: "DataAtoB", name: "A→B", num: 1, render: v => bytes(v) }, { k: "DataBtoA", name: "B→A", num: 1, render: v => bytes(v) },
    { k: "First", mono: 1 }, { k: "Last", mono: 1 }
  ],
  stats: [
    { k: "Protocol" }, { k: "Src", mono: 1 }, { k: "SrcPort", num: 1 }, { k: "Dst", mono: 1 }, { k: "DstPort", num: 1 },
    { k: "Packets", num: 1 }, { k: "Bytes", num: 1, render: v => bytes(v) }, { k: "DataBytes", num: 1, render: v => bytes(v) },
    { k: "DurationSec", name: "Duration(s)", num: 1 }
  ],
  dns: [
    { k: "Host" }, { k: "Type" }, { k: "Client", mono: 1 }, { k: "Server", mono: 1 },
    { k: "ResponseCode" }, { k: "Records", num: 1 }, { k: "DurationMs", num: 1 }, { k: "Answers", mono: 1 }, { k: "RequestTime", mono: 1 }
  ],
  http: [
    { k: "Method" }, { k: "Host" }, { k: "Path", mono: 1 }, { k: "Status", num: 1 },
    { k: "ContentType" }, { k: "ContentLength", num: 1 }, { k: "Client", mono: 1 }, { k: "Server", mono: 1 },
    { k: "UserAgent" }, { k: "RequestTime", mono: 1 }
  ]
};

async function renderSniffer(c) {
  $("#toolbar").innerHTML = "";
  c.innerHTML = `
    <div class="statline" id="sniffstat"></div>
    <div class="toolbar" id="snifftabs" style="border-top:0">
      <button class="ghost" data-v="conversations">Conversations</button>
      <button class="ghost" data-v="stats">Statistics</button>
      <button class="ghost" data-v="dns">DNS</button>
      <button class="ghost" data-v="http">HTTP</button>
      <span class="spacer"></span>
      <input id="filter" placeholder="filter…">
      <span class="count" id="count"></span>
      <button class="ghost" id="scsv">CSV</button>
    </div>
    <div id="sniffbody"><div class="msg">Press “Start” to begin capturing.</div></div>`;

  const stat = $("#sniffstat");
  async function drawStatus() {
    try {
      const s = await api("/api/sniff/status");
      stat.innerHTML = `
        <span><span class="dot ${s.Running ? "on" : "off"}"></span>${s.Running ? "Capturing" : "Stopped"}</span>
        <span>Packets <b>${s.Packets.toLocaleString("en")}</b></span>
        <span>Volume <b>${bytes(s.Bytes)}</b></span>
        <span>Conversations <b>${s.Conversations}</b></span>
        <span>DNS <b>${s.DnsQueries}</b></span>
        <span>HTTP <b>${s.HttpRequests}</b></span>
        ${s.Interfaces && s.Interfaces.length ? `<span>IF: <b>${esc(s.Interfaces.join(" · "))}</b></span>` : ""}
        <span class="spacer"></span>
        ${s.Running
          ? `<button class="danger" id="sstop">■ Stop</button>`
          : `<button id="sstart">▶ Start</button>`}
        <button class="ghost" id="sclear">Clear</button>`;
      if (s.Error) stat.append(el("span", { className: "neg", textContent: "⚠ " + s.Error, style: "flex-basis:100%" }));
      const b = id => $("#" + id, stat);
      if (b("sstart")) b("sstart").onclick = async () => { await sniffAct("start"); };
      if (b("sstop")) b("sstop").onclick = async () => { await sniffAct("stop"); };
      b("sclear").onclick = async () => { await sniffAct("clear"); };
    } catch (e) { stat.innerHTML = `<span class="neg">⚠ ${esc(e.message)}</span>`; }
  }
  async function sniffAct(a) {
    try { await api("/api/sniff/" + a, { method: "POST" }); } catch (e) { alert("⚠ " + e.message); }
    drawStatus();
  }

  $("#snifftabs").querySelectorAll("[data-v]").forEach(btn => btn.onclick = () => {
    SNIFF_VIEW = btn.dataset.v;
    $("#snifftabs").querySelectorAll("[data-v]").forEach(x => x.classList.toggle("active", x === btn));
    drawBody();
  });
  $("#snifftabs").querySelector('[data-v="conversations"]').classList.add("active");
  $("#filter").oninput = e => { FILTER = e.target.value.toLowerCase(); drawBody(); };
  $("#scsv").onclick = () => {
    CUR = { id: "sniff-" + SNIFF_VIEW, columns: SNIFF_COLS[SNIFF_VIEW] }; DATA = SNIFF_DATA; SORT = { k: null, dir: 1 }; exportData("csv");
  };

  async function drawBody() {
    try {
      SNIFF_DATA = await api("/api/sniff/" + SNIFF_VIEW);
      const cols = SNIFF_COLS[SNIFF_VIEW];
      let rows = SNIFF_DATA;
      if (FILTER) rows = rows.filter(r => cols.some(col => ("" + (r[col.k] ?? "")).toLowerCase().includes(FILTER)));
      $("#count").textContent = `${rows.length} / ${SNIFF_DATA.length}`;
      const body = $("#sniffbody");
      if (!rows.length) { body.innerHTML = `<div class="msg">No records yet.</div>`; return; }
      const thead = `<thead><tr>${cols.map(c => `<th>${esc(c.name || c.k)}</th>`).join("")}</tr></thead>`;
      const tb = rows.map(r => `<tr>${cols.map(c => `<td class="${c.mono ? "mono" : ""}">${c.render ? c.render(r[c.k], r) : esc(r[c.k])}</td>`).join("")}</tr>`).join("");
      body.innerHTML = `<table>${thead}<tbody>${tb}</tbody></table>`;
    } catch (e) { $("#sniffbody").innerHTML = `<div class="msg err">⚠ ${esc(e.message)}</div>`; }
  }

  drawStatus(); drawBody();
  SNIFF_TIMER = setInterval(() => { drawStatus(); drawBody(); }, 2000);
  // stop polling when leaving the tool
  const obs = new MutationObserver(() => { if (!document.body.contains(stat)) { clearInterval(SNIFF_TIMER); obs.disconnect(); } });
  obs.observe($("#content"), { childList: true });
}


$("#lang").onclick = async () => {
  if (REPORT.size && !confirm("The report you have collected will be emptied. Change the language?")) return;
  $("#lang").disabled = true;
  try { await api("/api/language", { method: "POST" }); REPORT.clear(); location.reload(); }
  catch (e) { $("#lang").disabled = false; alert(e.message); }
};

/* ------------------------------------------------------- boot */
buildNav();
welcome();
