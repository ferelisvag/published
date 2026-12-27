"use strict";
/*
*/


const SECRET_WORD = "(?:secret|password|passwd|passphrase|pwd|token|api[-_.]?key|access[-_.]?key)";
const SECRET_NAME = `(?!publickeytoken)[\\w.-]*?${SECRET_WORD}[\\w.-]*`;
const SECRET_VALUE = `(\\\\?"[^"\\r\\n]*"|'[^'\\r\\n]*'|[^\\s;&,"']+)`;
const SECRET_RULES = [

  [new RegExp(`(?<![\\w.-])(${SECRET_NAME}["']?\\s*[=:]\\s*)${SECRET_VALUE}`, "gi"), "$1***"],

  [new RegExp(`((?:^|\\s|")(?:--?|/)${SECRET_NAME}"?\\s+)(?![-/])${SECRET_VALUE}`, "gi"), "$1***"],

  [/\b([a-z][a-z0-9+.-]*:\/\/)[^\s\/"'@]+:[^\s\/"']*@/gi, "$1***@"],

  [/(^|[\s="'])(?!(?:mailto|sip|sips|xmpp|tel):)[\w.%-]+:[^\s:@\/\\"']+@(?=[\w-]+(?:\.[\w-]+)+|\[|localhost)/gi, "$1***@"],

  [/((?:^|\s)(?:--user(?:name)?(?:=|\s+)|-u\s+)"?[^\s:"'=]+):(?![\\\/])[^\s"']+/gi, "$1:***"],
  [/\b(Bearer\s+|Authorization:\s*Basic\s+)[A-Za-z0-9._~+\/=-]{8,}/g, "$1***"]
];
function maskSecrets(text, code) {
  let t = String(text);
  if (code) t = t.split(code).join("***");
  for (const [re, to] of SECRET_RULES) t = t.replace(re, to);
  return t;
}
function maskDeep(v, code) {
  if (typeof v === "string") return maskSecrets(v, code);
  if (Array.isArray(v)) return v.map(x => maskDeep(x, code));
  if (v && typeof v === "object") return Object.fromEntries(Object.entries(v).map(([k, x]) => [k, maskDeep(x, code)]));
  return v;
}


const PLAIN_NAMES = /^(administrator|admin|guest|defaultaccount|wdagutilityaccount|public|default|default user|all users|system|localsystem|user|users|owner|local service|network service|workgroup|nt authority|nt service|window manager|font driver host)$/i;
const SYSTEM_ACCOUNT = /^$|^(localsystem|(nt authority|nt service)\\.*|system|local service|network service|\.\\localsystem)$/i;
function makeAnonymizer(known = {}) {
  const names = new Map();
  const pools = {};
  const alias = (kind, value) => {
    const p = pools[kind] || (pools[kind] = new Map());
    const k = String(value).toLowerCase();
    if (!p.has(k)) p.set(k, `<${kind}-${p.size + 1}>`);
    return p.get(k);
  };
  const learn = (kind, value) => {
    const v = String(value ?? "").trim();
    if (v.length < 2 || PLAIN_NAMES.test(v) || v.startsWith("<")) return;
    if (!names.has(v.toLowerCase())) names.set(v.toLowerCase(), { real: v, to: alias(kind, v) });
  };
  const learnAccount = v => {
    if (SYSTEM_ACCOUNT.test(String(v ?? ""))) return;
    const parts = String(v).split("\\");
    if (parts.length > 1) learn("computer", parts[0] === "." ? "" : parts[0]);
    learn("user", parts[parts.length - 1].split("@")[0]);
  };
  learn("computer", known.host);
  if (known.user) learnAccount(known.user);

  const USER_PATH = /([\\\/](?:Users|home)[\\\/])([^\\\/"';,<>|:*?\r\n]+)/gi;
  function scan(row, toolId) {
    for (const [k, v] of Object.entries(row)) {
      if (typeof v !== "string") continue;
      for (const m of v.matchAll(USER_PATH)) learn("user", m[2]);
      if (/^(user|username|account|runas)$/i.test(k)) learnAccount(v);
      if (/^fullname$/i.test(k)) learn("name", v);
      if (toolId === "accounts" && k === "Name") learn("user", v);
      if (toolId === "printers" && k === "Driver" && String(row.Kind).startsWith("↳")) learnAccount(v);
      if (/ssid$/i.test(k) && !/^bssid$/i.test(k)) learn("network", v);
      if (toolId === "lan" && /^host$/i.test(k)) learn("device", v.split(".")[0]);
    }
  }
  const escapeRe = s => s.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  function text(value) {
    let t = String(value);

    t = t.replace(/(?<![0-9A-Fa-f:-])(?:[0-9A-Fa-f]{2}([:-]))(?:[0-9A-Fa-f]{2}\1){4}[0-9A-Fa-f]{2}(?![0-9A-Fa-f:-])/g, m => alias("MAC", m.replace(/-/g, ":")));
    t = t.replace(/[\w.+-]+@[\w-]+(?:\.[\w-]+)+/g, m => alias("email", m));
    t = t.replace(/\bS-1-5-21(?:-\d+){3,4}\b/g, m => alias("SID", m));
    t = t.replace(/(?<![\d.])(?:10\.\d{1,3}|192\.168|172\.(?:1[6-9]|2\d|3[01])|169\.254|100\.(?:6[4-9]|[7-9]\d|1[01]\d|12[0-7]))\.\d{1,3}\.\d{1,3}(?![\d]|\.\d)/g, m => alias("IP-local", m));
    t = t.replace(/(?<![0-9A-Fa-f:])(?:fe80|f[cd][0-9a-f]{2}|[23][0-9a-f]{3}):(?=[0-9a-f]*:)[0-9a-f:]+(?:%\w+)?/gi, m => alias("IPv6", m));
    t = t.replace(USER_PATH, (m, head, name) => PLAIN_NAMES.test(name) ? m : head + (names.get(name.trim().toLowerCase())?.to ?? alias("user", name)));

    for (const { real, to } of [...names.values()].sort((a, b) => b.real.length - a.real.length)) {
      if (real.length < 3) continue;
      t = t.replace(new RegExp(`(?<![\\p{L}\\p{N}])${escapeRe(real)}(?![\\p{L}\\p{N}])`, "giu"), () => to);
    }
    return t;
  }
  function row(r, toolId) {

    if (toolId === "vpn" && r.Kind === "Windows connection")
      r = { ...r, Name: r.Name && alias("VPN-connection", r.Name), Detail: r.Detail && alias("VPN-server", r.Detail) };
    return Object.fromEntries(Object.entries(r).map(([k, v]) => {
      if (typeof v !== "string" || !v) return [k, v];
      if (/serial/i.test(k)) return [k, "<serial>"];
      const hit = names.get(v.trim().toLowerCase());
      if (hit && /^(user|username|account|fullname|name|ssid|host|driver|k|v)$/i.test(k)) return [k, hit.to];
      return [k, text(v)];
    }));
  }
  return { scan, row, text };
}



const EVENT_RULES = [
  [/Kernel-Power/i, [41], "Serious", "The computer turned off or restarted without shutting down properly (power cut, freeze or blue screen)."],
  [/^EventLog$/i, [6008], "Caution", "The previous shutdown of the computer was unexpected."],
  [/^EventLog$/i, [6005, 6006, 6009, 6011, 6013], "Info", "Normal record when the computer starts, shuts down or runs."],
  [/WER-SystemErrorReporting|^BugCheck$/i, [1001], "Serious", "The computer showed a blue screen."],
  [/^disk$/i, [7], "Serious", "The drive has a bad spot. Back up your files and ask a technician."],
  [/^disk$/i, [11, 15], "Caution", "Communication problem with a drive. If it is external, check the cable. If it keeps happening, ask a technician."],
  [/^disk$/i, [51, 153, 157], "Caution", "A drive was slow, needed a second try or was removed suddenly. If it keeps happening, make a backup and ask a technician."],
  [/Ntfs/i, [55], "Serious", "Damage was found in the file system of a drive. Make a backup and ask a technician."],
  [/Ntfs/i, [98], "Info", "Windows checked a volume. If the message says “healthy”, it is fine."],
  [/WHEA-Logger/i, [1, 18, 20], "Serious", "The hardware reported an error that was not corrected. Ask a technician."],
  [/WHEA-Logger/i, [17, 19, 47], "Caution", "The hardware reported an error that corrected itself. If there are many, ask a technician."],
  [/^Display$/i, [4101], "Caution", "The graphics driver stopped and started again. If it keeps happening, update the driver."],
  [/Service Control Manager/i, [7000, 7001, 7009, 7011, 7022, 7023, 7024, 7026], "Caution", "A service or driver did not start or was slow to answer. If everything works, it usually does not matter."],
  [/Service Control Manager/i, [7031, 7034], "Caution", "A service closed unexpectedly."],
  [/Service Control Manager/i, [7040], "Info", "The way a service starts was changed."],
  [/Service Control Manager/i, [7045], "Caution", "A new service was installed. Normal if you installed a program, otherwise ask a technician."],
  [/^e2f|^e1[a-z]*express/i, [27], "Minor", "The network connection of an Intel adapter was interrupted. A few times is normal (e.g. the cable came out). If it happens often, check the cable and the port."],
  [/^Tcpip$/i, [4227, 4231], "Minor", "At some point Windows had trouble opening a new network connection, usually because too many were open. If it keeps happening and the internet drops, restart or ask a technician."],
  [/Hyper-V-Hypervisor/i, [167], "Minor", "Information from the virtual machine system (Hyper-V) about the protection settings of the processor. If everything works, usually nothing is needed."],
  [/DistributedCOM/i, [10016], "Harmless", "Very common Windows permission message. Usually ignored."],
  [/DistributedCOM/i, [10010], "Minor", "An internal part of a program was slow to answer."],
  [/DNS-Client|DNS Client/i, [1014], "Minor", "The name of a website was not found in time. If it happens often, check your internet."],
  [/^User32$/i, [1074], "Info", "A program or a user asked for a shutdown or restart."],
  [/Kernel-General/i, [1, 12, 13, 16], "Info", "Normal Windows record (time, startup, shutdown, settings)."],
  [/Time-Service/i, [37, 35, 36, 134, 158], "Info", "About the synchronisation of the clock."],
  [/WindowsUpdateClient/i, [20], "Caution", "A Windows update failed. See veagleUpdates."],
  [/WindowsUpdateClient/i, [19, 43, 44], "Info", "Normal Windows Update activity."],
  [/BitLocker-Driver/i, [24641], "Caution", "At startup an error was recorded when BitLocker (drive encryption) asked for the key. Often everything works normally. Make sure you know where the recovery key is. If you are asked for it or a drive does not open, ask a technician."],
  [/BitLocker/i, null, null, "Message from BitLocker (drive encryption). Make sure you know where the recovery key is."],
  [/Firewall/i, [2042], "Harmless", "Known message “Config Read Failed” in newer Windows 11. Microsoft has said it can be ignored.", /config read failed|more data is available/i],
  [/Firewall/i, [2004, 2005, 2006, 2052, 2097, 2099], "Info", "A firewall rule was added, changed or removed, usually when a program was installed."],
  [/Application Error/i, [1000], "Caution", "A program closed suddenly."],
  [/Application Hang/i, [1002], "Caution", "A program froze."],
  [/\.NET Runtime/i, [1026], "Caution", "A program closed because of an error."],
  [/Windows Error Reporting/i, [1001], "Info", "Error report to Microsoft. Usually comes together with another message."],
  [/MsiInstaller/i, [1033, 1034, 1035, 11707, 11724], "Info", "Installation, change or removal of a program."],
  [/Security-SPP/i, [900, 902, 903, 1003, 1033, 16384, 16394], "Info", "Normal activity of the Windows licence service."],
  [/Security-SPP/i, [8198], "Caution", "An activation check failed. See veagleLicense."],
  [/Security-Auditing/i, [4624, 4672, 4634, 4647, 4648], "Info", "Normal record of an account signing in or out."],
  [/Security-Auditing/i, [4625], "Caution", "Failed sign-in attempt (wrong password). If there are many and it was not you, ask a technician."],
  [/Security-Auditing/i, [4720, 4728, 4732], "Caution", "An account was created or received more rights. If you did not do it, ask a technician."],
  [/Eventlog/i, [1102, 104], "Caution", "Someone cleared an event log."]
];
const LEVEL_FALLBACK = { 1: "Serious", 2: "Caution", 3: "Minor" };
function explainEvent(e) {
  const rule = EVENT_RULES.find(([p, ids, , , words]) => p.test(e.Provider || "") && (!ids || ids.includes(+e.Id)) && (!words || words.test(e.Message || "")));
  const byLevel = LEVEL_FALLBACK[e.LevelNum] || "Info";
  if (rule) return { Severity: rule[2] || byLevel, Explanation: rule[3] };
  return { Severity: byLevel, Explanation: "There is no ready explanation. The severity comes from how Windows rated it." };
}



function judge(id, rows) {
  const n = f => rows.filter(f).length;
  const list = (f, k) => [...new Set(rows.filter(f).map(r => r[k]).filter(Boolean))].slice(0, 4).join(", ");
  const check = (count, bad, good) => count ? [["warn", bad]] : [["ok", good]];
  switch (id) {
    case "netdoctor": { const v = rows.find(r => r.Step === "VERDICT"); return v ? [[v.Result === "OK" ? "ok" : "warn", v.Detail]] : [["info", "No verdict in the rows of the report."]]; }
    case "security": {
      const out = [];
      const av = rows.filter(r => r.Category === "Antivirus" && r.State !== "Unknown");
      if (av.length) out.push(av.some(r => r.State === "On") ? ["ok", `Antivirus on: ${list(r => r.Category === "Antivirus" && r.State === "On", "Name")}.`] : ["warn", "No antivirus appears to be on."]);
      const off = r => r.Category === "Windows firewall" && r.State === "Off";
      if (n(off)) out.push(["warn", `Windows firewall is off (${list(off, "Name")}). That is fine only if you have a firewall from another company.`]);
      const found = n(r => r.State === "Detected");
      if (found) out.push(["warn", `Defender has recorded ${found} detections. Check the dates and files.`]);
      return out.length ? out : [["info", "See the rows of this section."]];
    }
    case "deviceproblems": return check(rows.length, `${rows.length} devices with a problem: ${list(() => true, "Name")}.`, "No device has a problem.");
    case "bluescreen": return check(rows.length, `${rows.length} blue screens or sudden shutdowns.`, "No blue screen in the period that was checked.");
    case "crashes": return check(rows.length, `${rows.length} program crashes or freezes: ${list(() => true, "App")}.`, "No program crashed in this period.");
    case "updates": { const c = n(r => r.Result === "Failed"); return check(c, `${c} updates failed (some may have been installed later).`, "No failed update in the list."); }
    case "drives": { const f = r => r.Drive && r.UsedPct >= 90; return check(n(f), `Almost full drives: ${list(f, "Drive")}.`, "There is enough space on the drives."); }
    case "diskhealth": { const f = r => (r.Health && r.Health !== "Healthy") || r.WearPct >= 80 || r.ReadErrors > 0; return check(n(f), `Drives that need a check: ${list(f, "Name")}. Make a backup.`, "The drives report that they are healthy."); }
    case "battery": { const f = r => r.WearPct >= 30; return check(n(f), "The battery is significantly worn (30% or more).", rows.length ? "The battery wear is within the usual range." : "There is no battery."); }
    case "license": { const f = r => r.State !== "Activated"; return check(n(f), `Does not appear activated: ${list(f, "Product")}.`, "The licences appear activated."); }
    case "printers": { const f = r => (r.Kind === "Printer" && /Offline|Stopped/.test(r.State) && r.Default === "Yes") || r.Jobs > 0; return check(n(f), `Printers with something pending: ${list(f, "Name")}.`, "No jobs waiting, and the default printer does not appear offline."); }
    case "accounts": { const f = r => r.Enabled === "Yes" && r.PasswordRequired === "No"; return check(n(f), `Enabled accounts that need no password: ${list(f, "Name")}.`, "All enabled accounts need a password."); }
    case "hosts": { const f = r => (r.Kind === "Proxy" && r.Value !== "Turned off") || /^Sends/.test(r.Note); return check(n(f), "There is a proxy or an entry that sends a name somewhere else. Fine only if you or your workplace set it.", "No proxy or suspicious redirect found."); }
    case "events": {
      const s = n(r => r.Severity === "Serious"), w = n(r => r.Severity === "Caution");
      return s || w ? [["warn", `Events: ${s} serious, ${w} to watch. See the “What it means” column.`]] : [["ok", "No serious event in the rows of the report."]];
    }
    case "servicecheck": { const f = r => r.Result === "Attention"; return check(n(f), `Services that need a check: ${list(f, "Name")}.`, "No service was found with the two problems that are checked."); }
    case "listening": { const f = r => r.Level === "Caution"; return check(n(f), `Ports that need attention: ${[...new Set(rows.filter(f).map(r => r.Port))].slice(0, 8).join(", ")}. Fine if you use this feature yourself.`, "No open port for remote access or databases was found."); }
    case "vpn": return rows.map(r => ["info", r.State ? `VPN “${r.Name}”: ${r.State.toLowerCase()}.` : r.Name + "."]);
    default: return [["info", `${rows.length} rows. Not assessed automatically.`]];
  }
}

if (typeof module !== "undefined") module.exports = { maskSecrets, maskDeep, makeAnonymizer, explainEvent, judge };
