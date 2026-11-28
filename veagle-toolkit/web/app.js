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
  if (!j.ok) throw new Error(j.error || ("HTTP " + r.status));
  return j.data;
};
const bytes = n => {
  if (n == null) return "";
  const u = ["B", "KB", "MB", "GB", "TB"]; let i = 0; n = +n;
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++; }
  return n.toFixed(i ? 1 : 0) + " " + u[i];
};
const esc = s => (s ?? "").toString().replace(/[&<>]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]));

/* ------------------------------------------------------- tool definitions */
const TOOLS = [
  { group: "Δίκτυο" },
  {
    id: "ports", name: "veaglePorts", icon: "🔌", title: "veaglePorts — Ανοιχτές θύρες",
    sub: "Συνδέσεις TCP/UDP και η διεργασία που τις άνοιξε (CurrPorts)",
    endpoint: "/api/ports", auto: 0,
    columns: [
      { k: "Protocol", render: v => `<span class="pill ${v.toLowerCase()}">${v}</span>` },
      { k: "State", render: v => v ? `<span class="pill ${v === "Established" ? "est" : v === "Listen" ? "lst" : ""}">${v}</span>` : "" },
      { k: "LocalAddress", mono: 1 }, { k: "LocalPort", mono: 1, num: 1 },
      { k: "RemoteAddress", mono: 1 }, { k: "RemotePort", mono: 1, num: 1 },
      { k: "Process" }, { k: "PID", num: 1 }, { k: "Path", mono: 1 }, { k: "Created", mono: 1 }
    ],
    rowActions: [
      { label: "Kill", cls: "danger", confirm: r => `Τερματισμός διεργασίας ${r.Process} (PID ${r.PID});`,
        run: async r => { await api("/api/ports/kill", { method: "POST", body: JSON.stringify({ pid: r.PID }) }); } },
      { label: "Close", show: r => r.Protocol === "TCP" && r.State === "Established",
        confirm: r => `Κλείσιμο της σύνδεσης προς ${r.RemoteAddress}:${r.RemotePort};`,
        run: async r => { await api("/api/ports/close", { method: "POST", body: JSON.stringify({ local: r.LocalAddress, lport: r.LocalPort, remote: r.RemoteAddress, rport: r.RemotePort }) }); } }
    ]
  },
  {
    id: "ping", name: "veaglePing", icon: "📡", title: "veaglePing — Πολλαπλό ping",
    sub: "Ping σε πολλούς hosts ταυτόχρονα (PingInfoView)",
    inputs: [
      { k: "hosts", type: "text", grow: 1, ph: "π.χ. 8.8.8.8, google.com, 1.1.1.1", def: "8.8.8.8, 1.1.1.1, google.com" },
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
    id: "resolve", name: "veagleResolver", icon: "🔎", title: "veagleResolver — Μαζική επίλυση",
    sub: "Ονόματα ↔ IP, με MAC για τοπικές IP (FastResolver)",
    inputs: [
      { k: "items", type: "text", grow: 1, ph: "ονόματα ή IP, χωρισμένα με κόμμα", def: "google.com, github.com, 1.1.1.1" },
      { k: "mac", type: "check", label: "MAC για τοπικές IP" }
    ],
    endpoint: q => `/api/resolve?items=${encodeURIComponent(q.items || "")}&mac=${q.mac ? "true" : "false"}`,
    manual: 1,
    columns: [{ k: "Input" }, { k: "Type" }, { k: "Resolved", mono: 1 }, { k: "MAC", mono: 1 }, { k: "Error", cls: "neg" }]
  },
  {
    id: "dns", name: "veagleDNS", icon: "📖", title: "veagleDNS — Εγγραφές DNS",
    sub: "A, AAAA, MX, NS, TXT, SOA, CNAME… (DNSDataView)",
    inputs: [
      { k: "names", type: "text", grow: 1, ph: "domain(s)", def: "google.com" },
      { k: "type", type: "select", label: "Type", options: ["A", "AAAA", "MX", "NS", "TXT", "SOA", "CNAME", "SRV", "PTR", "CAA"], def: "A" },
      { k: "server", type: "text", w: 150, ph: "DNS server (προαιρ.)" }
    ],
    endpoint: q => `/api/dns?names=${encodeURIComponent(q.names || "")}&type=${q.type || "A"}&server=${encodeURIComponent(q.server || "")}`,
    manual: 1,
    columns: [{ k: "Name" }, { k: "Type" }, { k: "TTL", num: 1 }, { k: "Value", mono: 1 }, { k: "Section" }]
  },
  {
    id: "route", name: "veagleRoute", icon: "🧭", title: "veagleRoute — Πίνακας δρομολόγησης",
    sub: "Όλες οι διαδρομές IPv4/IPv6 (NetRouteView)",
    endpoint: "/api/route",
    columns: [
      { k: "Destination", mono: 1 }, { k: "NextHop", mono: 1 }, { k: "Metric", num: 1 }, { k: "IfMetric", num: 1 },
      { k: "Interface" }, { k: "IfIndex", num: 1 }, { k: "Protocol" }, { k: "Type" }, { k: "Store" }
    ]
  },
  {
    id: "adapters", name: "VeagleInfoNet", icon: "🖧", title: "VeagleInfoNet — Κάρτες δικτύου",
    sub: "Προσαρμογείς, IP, πύλες, DNS, στατιστικά (AdapterWatch)",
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
    id: "latency", name: "veagleLatency", icon: "⏱️", title: "veagleLatency — Καθυστέρηση ανά σύνδεση",
    sub: "Latency για κάθε ενεργή απομακρυσμένη IP (NetworkLatencyView)",
    endpoint: "/api/latency", manual: 1,
    columns: [
      { k: "RemoteAddress", mono: 1 }, { k: "RemotePort", num: 1 },
      { k: "LatencyMs", num: 1, render: v => v == null ? '<span class="neg">timeout</span>' : v }, { k: "Process" }, { k: "PID", num: 1 }
    ]
  },
  {
    id: "wifi", name: "veagleWifi", icon: "📶", title: "veagleWifi — Δίκτυα Wi-Fi",
    sub: "Access points γύρω σου: σήμα, κανάλι, ασφάλεια (WifiInfoView)",
    endpoint: q => `/api/wifi?scan=${q.scan ? "true" : "false"}`,
    inputs: [{ k: "scan", type: "check", label: "Ενεργή σάρωση (~4s)" }],
    unwrap: d => d.items,
    columns: [
      { k: "Ssid", name: "SSID" }, { k: "Bssid", name: "BSSID", mono: 1 },
      { k: "Rssi", name: "RSSI", num: 1 }, { k: "Quality", name: "Σήμα%", num: 1, render: v => signalBar(v) },
      { k: "Band" }, { k: "Channel", num: 1 }, { k: "FrequencyMHz", name: "MHz", num: 1 },
      { k: "Phy", name: "PHY" }, { k: "Security" }, { k: "Cipher" },
      { k: "MaxBasicRate", name: "Rate", num: 1 }, { k: "Country" }, { k: "BeaconPeriod", num: 1 }
    ]
  },
  {
    id: "lan", name: "veagleLAN", icon: "🌐", title: "veagleLAN — Συσκευές στο δίκτυο",
    sub: "Σάρωση /24 με ARP + ping, MAC και όνομα (Wireless Network Watcher)",
    endpoint: "/api/lan", manual: 1, slow: "Σαρώνω το τοπικό /24… (λίγα δευτερόλεπτα)",
    columns: [{ k: "IPAddress", mono: 1 }, { k: "MAC", mono: 1 }, { k: "Vendor" }, { k: "Host" }, { k: "State" }]
  },
  {
    id: "shares", name: "veagleShares", icon: "📁", title: "veagleShares — Κοινόχρηστοι πόροι",
    sub: "Shares & εκτυπωτές ενός host, μαζί με κρυφά (NetResView)",
    inputs: [{ k: "server", type: "text", grow: 1, ph: "όνομα/IP host (κενό = τοπικός)" }],
    endpoint: q => `/api/shares?server=${encodeURIComponent(q.server || "")}`, manual: 1,
    columns: [{ k: "Name" }, { k: "Type" }, { k: "Hidden", render: v => v ? "✓" : "" }, { k: "Unc", mono: 1 }, { k: "Remark" }]
  },
  {
    id: "whois", name: "veagleWhois", icon: "🏷️", title: "veagleWhois — Domain / IP info",
    sub: "Στοιχεία domain ή IP μέσω RDAP (WhoisThisDomain / IPNetInfo)",
    inputs: [{ k: "q", type: "text", grow: 1, ph: "domain ή IP", def: "" }],
    endpoint: q => `/api/whois?q=${encodeURIComponent(q.q || "")}`, manual: 1, custom: renderWhois
  },
  {
    id: "wifihistory", name: "veagleWifiHistory", icon: "🕘", title: "veagleWifiHistory — Ιστορικό Wi-Fi",
    sub: "Συνδέσεις, αποσυνδέσεις και αποτυχίες (WifiHistoryView)",
    inputs: [
      { k: "days", type: "number", label: "Ημέρες", def: 30, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/wifihistory?days=${encodeURIComponent(q.days || "")}`,
    empty: "Δεν βρέθηκαν συμβάντα Wi-Fi σε αυτό το διάστημα.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Event" }, { k: "SSID" }, { k: "Reason" }, { k: "Adapter" }
    ]
  },
  { group: "Σύστημα" },
  {
    id: "process", name: "veagleProcess", icon: "⚙️", title: "veagleProcess — Διεργασίες",
    sub: "Όλες οι διεργασίες με path, γραμμή εντολών, μνήμη (CurrProcess)",
    endpoint: "/api/process",
    columns: [
      { k: "Name" }, { k: "PID", num: 1 }, { k: "PPID", num: 1 }, { k: "Threads", num: 1 }, { k: "Handles", num: 1 },
      { k: "WorkingSet", name: "Μνήμη", num: 1, render: v => bytes(v) }, { k: "Path", mono: 1 }, { k: "CommandLine", mono: 1 }, { k: "Created", mono: 1 }
    ],
    rowActions: [
      { label: "Kill", cls: "danger", confirm: r => `Τερματισμός ${r.Name} (PID ${r.PID});`,
        run: async r => { await api("/api/ports/kill", { method: "POST", body: JSON.stringify({ pid: r.PID }) }); } }
    ]
  },
  {
    id: "services", name: "veagleServices", icon: "🧩", title: "veagleServices — Υπηρεσίες",
    sub: "Υπηρεσίες Windows: κατάσταση, εκκίνηση, λογαριασμός (ServiWin)",
    endpoint: "/api/services",
    columns: [
      { k: "Name" }, { k: "DisplayName" },
      { k: "State", render: v => `<span class="${v === "Running" ? "pos" : ""}">${v}</span>` },
      { k: "StartMode" }, { k: "Account", mono: 1 }, { k: "PID", num: 1 }, { k: "Path", mono: 1 }, { k: "Description" }
    ]
  },
  {
    id: "startup", name: "veagleStartup", icon: "🚀", title: "veagleStartup — Αυτόματη εκκίνηση",
    sub: "Προγράμματα που ξεκινούν με τα Windows (WhatInStartup)",
    endpoint: "/api/startup",
    columns: [{ k: "Name" }, { k: "Command", mono: 1 }, { k: "Location", mono: 1 }, { k: "User" }]
  },
  {
    id: "tasks", name: "veagleTasks", icon: "📅", title: "veagleTasks — Προγραμματισμένες εργασίες",
    sub: "Task Scheduler (TaskSchedulerView)", endpoint: "/api/tasks", slow: "Διαβάζω τις εργασίες…",
    columns: [
      { k: "Name" }, { k: "Path", mono: 1 }, { k: "State" },
      { k: "Enabled", render: v => v ? "✓" : '<span class="neg">✗</span>' }, { k: "Author" }, { k: "Action", mono: 1 }, { k: "Description" }
    ]
  },
  {
    id: "drivers", name: "veagleDrivers", icon: "🔩", title: "veagleDrivers — Οδηγοί",
    sub: "Device drivers φορτωμένοι (DriverView)", endpoint: "/api/drivers",
    columns: [
      { k: "Name" }, { k: "DisplayName" },
      { k: "State", render: v => `<span class="${v === "Running" ? "pos" : ""}">${v}</span>` },
      { k: "StartMode" }, { k: "Type" }, { k: "Path", mono: 1 }
    ]
  },
  {
    id: "usb", name: "veagleUSB", icon: "🔌", title: "veagleUSB — USB συσκευές",
    sub: "Παρούσες USB συσκευές (USBDeview)", endpoint: "/api/usb",
    columns: [
      { k: "Name" },
      { k: "Status", render: v => `<span class="${v === "OK" ? "pos" : "neg"}">${v}</span>` },
      { k: "Class" }, { k: "Manufacturer" }, { k: "InstanceId", mono: 1 }
    ]
  },
  {
    id: "installed", name: "veagleInstalled", icon: "📦", title: "veagleInstalled — Εγκατεστημένα",
    sub: "Προγράμματα από το μητρώο (UninstallView)", endpoint: "/api/installed",
    columns: [
      { k: "DisplayName" }, { k: "DisplayVersion" }, { k: "Publisher" }, { k: "InstallDate" },
      { k: "EstimatedSize", name: "Μέγεθος", num: 1, render: v => bytes(v) }, { k: "InstallLocation", mono: 1 }
    ]
  },
  {
    id: "events", name: "veagleEvents", icon: "📜", title: "veagleEvents — Αρχείο συμβάντων",
    sub: "Event Log: System/Application/Security… (FullEventLogView)",
    inputs: [
      { k: "log", type: "select", label: "Log", options: ["System", "Application", "Security", "Setup"], def: "System" },
      { k: "level", type: "select", label: "Level", options: ["All", "Critical", "Error", "Warning", "Information"], def: "All" },
      { k: "max", type: "number", label: "Max", def: 200, min: 1, max: 2000, w: 80 },
      { k: "hours", type: "number", label: "Ώρες", def: 24, min: 1, max: 720, w: 70 }
    ],
    endpoint: q => `/api/events?log=${q.log || "System"}&level=${q.level || "All"}&max=${q.max || 200}&hours=${q.hours || 24}`,
    manual: 1,
    columns: [{ k: "TimeCreated", mono: 1 }, { k: "Level" }, { k: "Id", num: 1 }, { k: "Provider" }, { k: "Message" }]
  },
  {
    id: "sysinfo", name: "veagleSystem", icon: "🖥️", title: "veagleSystem — Σύνοψη",
    sub: "Κατάσταση συστήματος και της σουίτας",
    endpoint: "/api/sysinfo", custom: renderSysinfo
  },
  {
    id: "battery", name: "veagleBattery", icon: "🔋", title: "veagleBattery — Μπαταρία",
    sub: "Φόρτιση και φθορά μπαταρίας (BatteryInfoView)",
    endpoint: "/api/battery",
    empty: "Δεν βρέθηκε μπαταρία (συνήθως σε σταθερό υπολογιστή).",
    columns: [
      { k: "Name" }, { k: "Maker" }, { k: "ChargePct", name: "Φόρτιση%", num: 1 }, { k: "WearPct", name: "Φθορά%", num: 1 }, { k: "DesignmWh", name: "Αρχική mWh", num: 1 }, { k: "FullmWh", name: "Τώρα mWh", num: 1 }, { k: "Cycles", name: "Κύκλοι", num: 1 }
    ]
  },
  {
    id: "monitors", name: "veagleMonitors", icon: "🖵", title: "veagleMonitors — Οθόνες",
    sub: "Μοντέλο, μέγεθος και έτος κατασκευής (MonitorInfoView)",
    endpoint: "/api/monitors",
    columns: [
      { k: "Model" }, { k: "Maker" }, { k: "Inches", name: "Ίντσες", num: 1 }, { k: "Year", name: "Έτος", num: 1 }, { k: "Week", name: "Εβδομάδα", num: 1 }, { k: "Serial", mono: 1 }, { k: "Active", render: v => v ? "✓" : "" }
    ]
  },
  {
    id: "security", name: "veagleSecurity", icon: "🛡️", title: "veagleSecurity — Ασφάλεια",
    sub: "Antivirus, firewall και εντοπισμοί του Defender (SecuritySoftView / WinDefLogView)",
    endpoint: "/api/security",
    slow: "Ρωτάω τα Windows για την προστασία…",
    columns: [
      { k: "Category" }, { k: "Name" }, { k: "State", name: "Κατάσταση", render: v => `<span class="${v === "Ενεργό" ? "pos" : v === "Ανενεργό" ? "neg" : ""}">${esc(v)}</span>` }, { k: "Detail" }
    ]
  },
  {
    id: "addons", name: "veagleAddons", icon: "🧱", title: "veagleAddons — Επεκτάσεις browser",
    sub: "Chrome, Edge, Brave, Firefox του δικού σου λογαριασμού (BrowserAddonsView)",
    endpoint: "/api/addons",
    empty: "Δεν βρέθηκαν επεκτάσεις.",
    columns: [
      { k: "Browser" }, { k: "Profile" }, { k: "Name" }, { k: "Version" }, { k: "Enabled" }, { k: "Permissions" }, { k: "Id", mono: 1 }
    ]
  },
  { group: "Ιστορικό & βλάβες" },
  {
    id: "bluescreen", name: "veagleBlueScreen", icon: "🟦", title: "veagleBlueScreen — Μπλε οθόνες",
    sub: "Μπλε οθόνες και απότομα σβησίματα από το αρχείο συμβάντων (BlueScreenView)",
    inputs: [
      { k: "days", type: "number", label: "Ημέρες", def: 90, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/bluescreen?days=${encodeURIComponent(q.days || "")}`,
    empty: "Καμία μπλε οθόνη ή απότομο σβήσιμο σε αυτό το διάστημα.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Kind" }, { k: "Code", mono: 1 }, { k: "Name", mono: 1 }, { k: "Info", mono: 1 }
    ]
  },
  {
    id: "crashes", name: "veagleCrashes", icon: "💥", title: "veagleCrashes — Κρασαρίσματα προγραμμάτων",
    sub: "Προγράμματα που έκλεισαν απότομα ή κόλλησαν (AppCrashView)",
    inputs: [
      { k: "days", type: "number", label: "Ημέρες", def: 30, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/crashes?days=${encodeURIComponent(q.days || "")}`,
    empty: "Κανένα πρόγραμμα δεν κράσαρε σε αυτό το διάστημα.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Kind" }, { k: "App" }, { k: "Version" }, { k: "Module" }, { k: "Code", mono: 1 }, { k: "Path", mono: 1 }
    ]
  },
  {
    id: "ontimes", name: "veagleOnTimes", icon: "⏲️", title: "veagleOnTimes — Άνοιγμα και κλείσιμο",
    sub: "Πότε άνοιξε, έκλεισε ή κοιμήθηκε ο υπολογιστής (TurnedOnTimesView)",
    inputs: [
      { k: "days", type: "number", label: "Ημέρες", def: 30, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/ontimes?days=${encodeURIComponent(q.days || "")}`,
    empty: "Δεν βρέθηκαν συμβάντα σε αυτό το διάστημα.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Event" }, { k: "Detail" }
    ]
  },
  {
    id: "updates", name: "veagleUpdates", icon: "🔄", title: "veagleUpdates — Ιστορικό Windows Update",
    sub: "Τι εγκαταστάθηκε και τι απέτυχε (WinUpdatesView)",
    inputs: [
      { k: "max", type: "number", label: "Max", def: 100, min: 1, max: 500, w: 80 }
    ],
    endpoint: q => `/api/updates?max=${encodeURIComponent(q.max || "")}`,
    empty: "Τα Windows δεν έχουν ιστορικό ενημερώσεων.",
    slow: "Διαβάζω το ιστορικό ενημερώσεων…",
    columns: [
      { k: "Date", mono: 1 }, { k: "Result", render: v => `<span class="${v === "Επιτυχία" ? "pos" : v === "Απέτυχε" ? "neg" : ""}">${esc(v)}</span>` }, { k: "Operation" }, { k: "KB", mono: 1 }, { k: "Title" }, { k: "Error", mono: 1 }
    ]
  },
  {
    id: "boot", name: "veagleBoot", icon: "🐢", title: "veagleBoot — Καθυστέρηση εκκίνησης",
    sub: "Πόσο άργησε η εκκίνηση και ποιος την καθυστέρησε (BootPerformanceView)",
    admin: 1,
    inputs: [
      { k: "days", type: "number", label: "Ημέρες", def: 90, min: 1, max: 365, w: 80 }
    ],
    endpoint: q => `/api/boot?days=${encodeURIComponent(q.days || "")}`,
    empty: "Δεν βρέθηκαν καταγραφές εκκίνησης.",
    columns: [
      { k: "Time", mono: 1 }, { k: "Kind" }, { k: "Name" }, { k: "Seconds", name: "Δευτ.", num: 1 }, { k: "ExtraSeconds", name: "Επιπλέον δευτ.", num: 1 }, { k: "Id", num: 1 }
    ]
  },
  { group: "Δίσκοι" },
  {
    id: "drives", name: "veagleDrives", icon: "💽", title: "veagleDrives — Τόμοι",
    sub: "Δίσκοι/τόμοι, χώρος και υγεία (DriveLetterView)", endpoint: "/api/drives",
    columns: [
      { k: "Drive" }, { k: "Label" }, { k: "FS" }, { k: "Type" },
      { k: "Health", render: v => `<span class="${v === "Healthy" ? "pos" : "neg"}">${v}</span>` },
      { k: "Size", num: 1, render: v => bytes(v) }, { k: "Free", num: 1, render: v => bytes(v) },
      { k: "UsedPct", name: "Χρήση%", num: 1, render: v => signalBar(v, true) }
    ]
  },
  {
    id: "diskhealth", name: "veagleDiskHealth", icon: "🩺", title: "veagleDiskHealth — Υγεία δίσκων",
    sub: "Υγεία, θερμοκρασία και φθορά, όπου τις δίνουν τα Windows (DiskSmartView)",
    endpoint: "/api/diskhealth",
    columns: [
      { k: "Name" }, { k: "Media" }, { k: "Bus" }, { k: "Size", num: 1, render: v => bytes(v) }, { k: "Health", render: v => `<span class="${v === "Healthy" ? "pos" : "neg"}">${esc(v)}</span>` }, { k: "Status" }, { k: "TempC", name: "°C", num: 1 }, { k: "WearPct", name: "Φθορά%", num: 1 }, { k: "PowerOnHours", name: "Ώρες λειτουργίας", num: 1 }, { k: "ReadErrors", name: "Σφάλματα ανάγνωσης", num: 1 }, { k: "Note" }
    ]
  },
  {
    id: "folders", name: "veagleFolders", icon: "🗂️", title: "veagleFolders — Μέγεθος φακέλων",
    sub: "Ποιοι φάκελοι πιάνουν τον χώρο (FoldersReport)",
    inputs: [
      { k: "path", type: "text", grow: 1, ph: "φάκελος, π.χ. C:\\Users (κενό = ο δικός σου φάκελος)" }
    ],
    endpoint: q => `/api/folders?path=${encodeURIComponent(q.path || "")}`,
    slow: "Μετράω φακέλους… (έως περίπου 1 λεπτό)",
    columns: [
      { k: "Folder" }, { k: "Size", name: "Μέγεθος", num: 1, render: v => v == null ? "" : bytes(v) }, { k: "Files", name: "Αρχεία", num: 1 }, { k: "Note" }, { k: "Path", mono: 1 }
    ]
  },
  {
    id: "hash", name: "veagleHash", icon: "#️⃣", title: "veagleHash — Αποτύπωμα αρχείου",
    sub: "SHA256, SHA1, MD5 για έλεγχο ότι ένα αρχείο κατέβηκε σωστά (HashMyFiles)",
    inputs: [
      { k: "path", type: "text", grow: 1, ph: "διαδρομή αρχείου ή φακέλου" },
      { k: "expect", type: "text", w: 220, ph: "αναμενόμενο (προαιρ.)" }
    ],
    endpoint: q => `/api/hash?path=${encodeURIComponent(q.path || "")}&expect=${encodeURIComponent(q.expect || "")}`,
    empty: "Ο φάκελος δεν έχει αρχεία.",
    slow: "Υπολογίζω…",
    columns: [
      { k: "File" }, { k: "Size", num: 1, render: v => bytes(v) }, { k: "Match", name: "Σύγκριση", render: v => `<span class="${v === "ΙΔΙΟ" ? "pos" : "neg"}">${esc(v)}</span>` }, { k: "SHA256", mono: 1 }, { k: "SHA1", mono: 1 }, { k: "MD5", mono: 1 }, { k: "Note" }, { k: "Path", mono: 1 }
    ]
  },
  { group: "Καταγραφή πακέτων" },
  {
    id: "sniff", name: "VeagleSniff", icon: "🛰️", title: "VeagleSniff — Sniffer",
    sub: "Καταγραφή IP πακέτων: συνομιλίες, στατιστικά, DNS, HTTP (SmartSniff/NetworkTrafficView). Χρειάζεται Administrator.",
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

/* ------------------------------------------------------- οδηγίες για αρχάριους */
const HELP = {
  "wifihistory": "Πότε συνδέθηκε ή αποσυνδέθηκε ο υπολογιστής από δίκτυα Wi-Fi.",
  "battery": "Πόσο έχει φθαρεί η μπαταρία του laptop. Φθορά 20% σημαίνει ότι κρατά πια το 80% της αρχικής.",
  "monitors": "Ποιες οθόνες έχεις και πότε κατασκευάστηκαν.",
  "security": "Αν είναι ενεργά το antivirus και το τείχος προστασίας, και τι έχει βρει ο Defender.",
  "addons": "Τα πρόσθετα των browsers σου και τι άδειες έχουν. Δεν διαβάζει ιστορικό, cookies ή κωδικούς.",
  "bluescreen": "Πότε έβγαλε μπλε οθόνη ή έσβησε απότομα ο υπολογιστής. Ο κωδικός βοηθά τον τεχνικό.",
  "crashes": "Ποια προγράμματα έκλεισαν μόνα τους ή κόλλησαν, και πότε.",
  "ontimes": "Πότε άνοιξε και πότε έκλεισε ο υπολογιστής. Με τη γρήγορη εκκίνηση των Windows κάποια κλεισίματα φαίνονται σαν αναστολή ή λείπουν.",
  "updates": "Οι ενημερώσεις των Windows. Δεν ψάχνει ούτε εγκαθιστά καινούργιες.",
  "boot": "Πόσα δευτερόλεπτα πήρε η εκκίνηση και ποια προγράμματα ή οδηγοί την καθυστέρησαν. Θέλει διαχειριστή.",
  "diskhealth": "Αν οι δίσκοι δηλώνουν ότι είναι καλά. Θερμοκρασία και φθορά θέλουν διαχειριστή και δεν τις δίνουν όλοι οι δίσκοι.",
  "folders": "Δείχνει πόσο χώρο πιάνει κάθε υποφάκελος. Δεν σβήνει τίποτα.",
  "hash": "Αν η σελίδα που κατέβασες κάτι γράφει έναν αριθμό SHA256, επικόλλησέ τον στο «αναμενόμενο». Διαδρομή: δεξί κλικ στο αρχείο → «Αντιγραφή ως διαδρομή». Για φάκελο δείχνει τα πρώτα 50 αρχεία του.",
  "ports": "Ποια προγράμματα έχουν ανοιχτές συνδέσεις. Το Kill κλείνει το πρόγραμμα, το Close μόνο τη σύνδεση (θέλει διαχειριστή).",
  "ping": "Ελέγχει αν απαντούν υπολογιστές ή ιστοσελίδες. Γράψε διευθύνσεις χωρισμένες με κόμμα.",
  "resolve": "Βρίσκει την IP ενός ονόματος ή το όνομα μιας IP.",
  "dns": "Δείχνει τις εγγραφές DNS ενός domain. Γράψε π.χ. google.com.",
  "route": "Δείχνει από πού περνά η κίνηση του υπολογιστή σου.",
  "adapters": "Οι κάρτες δικτύου σου: IP, πύλη, DNS.",
  "latency": "Πόσο γρήγορα απαντά κάθε διεύθυνση με την οποία μιλά τώρα ο υπολογιστής σου (στέλνει ένα ping σε καθεμία). Μπορεί να αργήσει.",
  "wifi": "Τα δίκτυα Wi-Fi γύρω σου. Τσέκαρε «Ενεργή σάρωση» για φρέσκα αποτελέσματα.",
  "lan": "Ποιες συσκευές υπάρχουν στο τοπικό σου δίκτυο. Χρησιμοποίησέ το μόνο σε δικό σου δίκτυο.",
  "shares": "Κοινόχρηστοι φάκελοι και εκτυπωτές. Άφησε κενό για τον δικό σου υπολογιστή.",
  "whois": "Σε ποιον ανήκει ένα domain ή μια IP. Αυτό που γράφεις στέλνεται στο rdap.org.",
  "process": "Τα προγράμματα που τρέχουν τώρα. Μην κλείσεις κάτι που δεν ξέρεις.",
  "services": "Οι υπηρεσίες των Windows. Μόνο προβολή.",
  "startup": "Τι ξεκινά μόνο του μαζί με τα Windows. Μόνο προβολή.",
  "tasks": "Οι προγραμματισμένες εργασίες. Μόνο προβολή.",
  "drivers": "Οι οδηγοί συστήματος. Μόνο προβολή.",
  "usb": "Οι συνδεδεμένες συσκευές USB.",
  "installed": "Τα εγκατεστημένα προγράμματα. Μόνο προβολή.",
  "events": "Το ημερολόγιο συμβάντων των Windows. Το Security θέλει διαχειριστή.",
  "sysinfo": "Λίγα στοιχεία για τον υπολογιστή σου και για το Veagle.",
  "drives": "Πόσος χώρος μένει σε κάθε δίσκο."
};
function helpBox(t) {
  return `<div class="msg"><p>${HELP[t.id] || ""}</p><p>Πάτα <b>▶ Εκτέλεση</b>. Τίποτα δεν τρέχει πριν το πατήσεις.</p></div>`;
}
function welcome() {
  $("#toolbar").innerHTML = "";
  $("#content").innerHTML = `<div class="msg"><h2>Καλώς ήρθες</h2>
    <p>1. Διάλεξε ένα εργαλείο από αριστερά.</p><p>2. Διάβασε τι κάνει και πάτα <b>▶ Εκτέλεση</b>.</p>
    <p>3. Όταν τελειώσεις, κλείσε το μαύρο παράθυρο.</p><p>Όσα γράφουν <b>admin</b> θέλουν το αρχείο VEAGLE-Admin.</p></div>`;
}

/* ------------------------------------------------------- nav */
function buildNav() {
  const nav = $("#toolnav");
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
    $("#toolbar").append(el("button", { textContent: "▶ Εκτέλεση", onclick: () => renderSysinfo($("#content")) }));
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
    tb.append(el("button", { textContent: "▶ Εκτέλεση", onclick: () => refresh() }));
    tb.append(el("span", { className: "spacer" }));
    tb.append(el("input", { id: "filter", placeholder: "φίλτρο…", oninput: e => { FILTER = e.target.value.toLowerCase(); renderTable(); } }));
    tb.append(el("span", { className: "count", id: "count" }));
    tb.append(el("button", { className: "ghost", textContent: "CSV", onclick: () => exportData("csv") }));
    tb.append(el("button", { className: "ghost", textContent: "JSON", onclick: () => exportData("json") }));
  }
}

/* ------------------------------------------------------- fetch + table */
async function refresh() {
  if (!CUR || !CUR.endpoint) return;
  const tool = CUR, q = qget();
  const url = typeof CUR.endpoint === "function" ? CUR.endpoint(q) : CUR.endpoint;
  $("#content").innerHTML = `<div class="msg"><span class="spin"></span>${CUR.slow || "Φόρτωση…"}</div>`;
  try {
    let d = await api(url);
    if (tool !== CUR) return;   // άλλαξες εργαλείο στο μεταξύ
    if (CUR.unwrap) d = CUR.unwrap(d);
    DATA = Array.isArray(d) ? d : [d];
    renderTable();
  } catch (e) {
    if (tool !== CUR) return;
    $("#content").innerHTML = `<div class="msg err">⚠ ${esc(e.message)}</div>`;
    $("#count") && ($("#count").textContent = "");
  }
}

function sortedFiltered() {
  let rows = DATA;
  if (FILTER) rows = rows.filter(r => CUR.columns.some(c => (r[c.k] ?? "").toString().toLowerCase().includes(FILTER)));
  if (SORT.k) {
    const col = CUR.columns.find(c => c.k === SORT.k);
    rows = [...rows].sort((a, b) => {
      let x = a[SORT.k], y = b[SORT.k];
      if (col && col.num) { x = +x || -Infinity; y = +y || -Infinity; return (x - y) * SORT.dir; }
      return ("" + (x ?? "")).localeCompare("" + (y ?? ""), "el", { numeric: true }) * SORT.dir;
    });
  }
  return rows;
}

function renderTable() {
  if (!CUR.columns) return;
  const rows = sortedFiltered();
  const cnt = $("#count"); if (cnt) cnt.textContent = `${rows.length} / ${DATA.length} γραμμές`;
  if (!DATA.length) { $("#content").innerHTML = `<div class="msg">${esc(CUR.empty || "Καμία γραμμή.")}</div>`; return; }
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
  let text, mime, ext;
  if (fmt === "json") { text = JSON.stringify(rows, null, 2); mime = "application/json"; ext = "json"; }
  else {
    const cols = CUR.columns.map(c => c.k);
    const q = s => `"${("" + (s ?? "")).replace(/"/g, '""')}"`;
    // BOM για ελληνικά στο Excel· τιμές που αρχίζουν σαν τύπος μένουν απλό κείμενο
    const safe = v => typeof v === "string" && /^[=+\-@]/.test(v) ? "'" + v : v;
    text = "\ufeff" + [cols.join(","), ...rows.map(r => cols.map(c => q(safe(r[c]))).join(",")), q("Δημιουργήθηκε με Veagle Toolkit · ferelis.gr")].join("\r\n");
    mime = "text/csv"; ext = "csv";
  }
  const a = el("a", { href: URL.createObjectURL(new Blob([text], { type: mime })), download: `${CUR.id}-${Date.now()}.${ext}` });
  a.click(); URL.revokeObjectURL(a.href);
}

/* ------------------------------------------------------- custom: whois */
async function renderWhois(c) {
  const tb = $("#toolbar"); tb.innerHTML = "";
  const inp = el("input", { className: "grow", placeholder: "domain ή IP", value: "" });
  inp.dataset.inp = "q"; inp.onkeydown = e => { if (e.key === "Enter") go(); };
  tb.append(inp, el("button", { textContent: "▶ Αναζήτηση", onclick: () => go() }));
  c.innerHTML = `<div class="msg">Γράψε domain ή IP και πάτα Αναζήτηση.</div>`;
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
    const kv = Object.entries(d).map(([k, v]) =>
      `<div>${esc(k)}</div><div class="mono">${v === true ? "✓ ναι" : v === false ? "✗ όχι" : esc(v)}</div>`).join("");
    let warn = "";
    if (!d.Admin) warn += `<div class="banner warn">Τρέχεις χωρίς Administrator. Τα veagleShares/VeagleSniff και το κλείσιμο συνδέσεων/διεργασιών μπορεί να είναι περιορισμένα.</div>`;
    if (!d.NativeHelpers) warn += `<div class="banner warn">Οι native βοηθοί δεν φορτώθηκαν — Wi-Fi, shares και sniffer είναι ανενεργά.</div>`;
    c.innerHTML = warn + `<div class="pad"><div class="kv">${kv}</div></div>`;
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
    { k: "DurationSec", name: "Διάρκεια(s)", num: 1 }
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
      <button class="ghost" data-v="conversations">Συνομιλίες</button>
      <button class="ghost" data-v="stats">Στατιστικά</button>
      <button class="ghost" data-v="dns">DNS</button>
      <button class="ghost" data-v="http">HTTP</button>
      <span class="spacer"></span>
      <input id="filter" placeholder="φίλτρο…" oninput="">
      <span class="count" id="count"></span>
      <button class="ghost" id="scsv">CSV</button>
    </div>
    <div id="sniffbody"><div class="msg">Πάτα «Έναρξη» για καταγραφή.</div></div>`;

  const stat = $("#sniffstat");
  async function drawStatus() {
    try {
      const s = await api("/api/sniff/status");
      stat.innerHTML = `
        <span><span class="dot ${s.Running ? "on" : "off"}"></span>${s.Running ? "Καταγραφή" : "Σταματημένο"}</span>
        <span>Πακέτα <b>${s.Packets.toLocaleString("el")}</b></span>
        <span>Όγκος <b>${bytes(s.Bytes)}</b></span>
        <span>Συνομιλίες <b>${s.Conversations}</b></span>
        <span>DNS <b>${s.DnsQueries}</b></span>
        <span>HTTP <b>${s.HttpRequests}</b></span>
        ${s.Interfaces && s.Interfaces.length ? `<span>IF: <b>${esc(s.Interfaces.join(" · "))}</b></span>` : ""}
        <span class="spacer"></span>
        ${s.Running
          ? `<button class="danger" id="sstop">■ Διακοπή</button>`
          : `<button id="sstart">▶ Έναρξη</button>`}
        <button class="ghost" id="sclear">Καθαρισμός</button>`;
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
    CUR = { id: "sniff-" + SNIFF_VIEW, columns: SNIFF_COLS[SNIFF_VIEW] }; DATA = SNIFF_DATA; exportData("csv");
  };

  async function drawBody() {
    try {
      SNIFF_DATA = await api("/api/sniff/" + SNIFF_VIEW);
      const cols = SNIFF_COLS[SNIFF_VIEW];
      let rows = SNIFF_DATA;
      if (FILTER) rows = rows.filter(r => cols.some(col => ("" + (r[col.k] ?? "")).toLowerCase().includes(FILTER)));
      $("#count").textContent = `${rows.length} / ${SNIFF_DATA.length}`;
      const body = $("#sniffbody");
      if (!rows.length) { body.innerHTML = `<div class="msg">Καμία εγγραφή ακόμη.</div>`; return; }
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

/* ------------------------------------------------------- boot */
buildNav();
welcome();
