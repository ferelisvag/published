// Veagle native helpers: TCP close, WLAN BSS scan, SMB share enumeration, raw-socket sniffer.
// Compiled at startup with Add-Type (no .NET SDK required).
using System;
using System.Collections.Generic;
using System.Net;
using System.Net.NetworkInformation;
using System.Net.Sockets;
using System.Runtime.InteropServices;
using System.Text;
using System.Threading;

namespace Veagle
{
    // ------------------------------------------------------------------ TCP close
    public static class TcpCloser
    {
        [StructLayout(LayoutKind.Sequential)]
        struct MIB_TCPROW { public uint dwState, dwLocalAddr, dwLocalPort, dwRemoteAddr, dwRemotePort; }

        [DllImport("iphlpapi.dll")]
        static extern uint SetTcpEntry(ref MIB_TCPROW row);

        static uint Addr(string ip) { return BitConverter.ToUInt32(IPAddress.Parse(ip).GetAddressBytes(), 0); }
        static uint Port(int p) { return (uint)(ushort)IPAddress.HostToNetworkOrder((short)p); }

        // Returns 0 on success, otherwise a Win32 error code (5 = access denied).
        public static uint Close(string localAddr, int localPort, string remoteAddr, int remotePort)
        {
            var r = new MIB_TCPROW
            {
                dwState = 12, // MIB_TCP_STATE_DELETE_TCB
                dwLocalAddr = Addr(localAddr), dwLocalPort = Port(localPort),
                dwRemoteAddr = Addr(remoteAddr), dwRemotePort = Port(remotePort)
            };
            return SetTcpEntry(ref r);
        }
    }

    // ------------------------------------------------------------------ Wi-Fi
    public class WifiBss
    {
        public string Ssid { get; set; }
        public string Bssid { get; set; }
        public int Rssi { get; set; }
        public int Quality { get; set; }
        public double FrequencyMHz { get; set; }
        public int Channel { get; set; }
        public string Band { get; set; }
        public string Phy { get; set; }
        public string Security { get; set; }
        public string Cipher { get; set; }
        public int BeaconPeriod { get; set; }
        public string Country { get; set; }
        public string BssType { get; set; }
        public double MaxBasicRate { get; set; }
        public string Interface { get; set; }
        public string IeHex { get; set; }
    }

    public class WifiResult
    {
        public List<WifiBss> Items { get; set; }
        public int Code { get; set; }
        public string Error { get; set; }
        public int Interfaces { get; set; }
        public WifiResult() { Items = new List<WifiBss>(); }
    }

    public static class Wlan
    {
        [DllImport("wlanapi.dll")] static extern uint WlanOpenHandle(uint ver, IntPtr res, out uint neg, out IntPtr h);
        [DllImport("wlanapi.dll")] static extern uint WlanCloseHandle(IntPtr h, IntPtr res);
        [DllImport("wlanapi.dll")] static extern uint WlanEnumInterfaces(IntPtr h, IntPtr res, out IntPtr list);
        [DllImport("wlanapi.dll")] static extern uint WlanScan(IntPtr h, ref Guid g, IntPtr ssid, IntPtr ie, IntPtr res);
        [DllImport("wlanapi.dll")] static extern uint WlanGetNetworkBssList(IntPtr h, ref Guid g, IntPtr ssid, int bssType, bool sec, IntPtr res, out IntPtr list);
        [DllImport("wlanapi.dll")] static extern void WlanFreeMemory(IntPtr p);

        static readonly Dictionary<int, string> PhyNames = new Dictionary<int, string> {
            {1,"FHSS"},{2,"DSSS"},{4,"802.11a"},{5,"802.11b"},{6,"802.11g"},{7,"802.11n"},
            {8,"802.11ac"},{9,"802.11ad"},{10,"802.11ax"},{11,"802.11be"}
        };

        public static WifiResult GetBss(bool scan)
        {
            var res = new WifiResult();
            uint neg; IntPtr h;
            uint rc = WlanOpenHandle(2, IntPtr.Zero, out neg, out h);
            if (rc != 0) { res.Code = (int)rc; res.Error = "WlanOpenHandle " + rc; return res; }
            try
            {
                IntPtr list;
                rc = WlanEnumInterfaces(h, IntPtr.Zero, out list);
                if (rc != 0) { res.Code = (int)rc; res.Error = "WlanEnumInterfaces " + rc; return res; }
                int n = Marshal.ReadInt32(list, 0);
                var ifs = new List<KeyValuePair<Guid, string>>();
                for (int i = 0; i < n; i++)
                {
                    IntPtr p = list + 8 + i * 532;
                    var g = new byte[16]; Marshal.Copy(p, g, 0, 16);
                    ifs.Add(new KeyValuePair<Guid, string>(new Guid(g), Marshal.PtrToStringUni(p + 16)));
                }
                WlanFreeMemory(list);
                res.Interfaces = ifs.Count;

                if (scan)
                {
                    foreach (var it in ifs) { var g = it.Key; WlanScan(h, ref g, IntPtr.Zero, IntPtr.Zero, IntPtr.Zero); }
                    if (ifs.Count > 0) Thread.Sleep(3500);
                }

                foreach (var it in ifs)
                {
                    var g = it.Key; IntPtr bl;
                    rc = WlanGetNetworkBssList(h, ref g, IntPtr.Zero, 3, false, IntPtr.Zero, out bl);
                    if (rc != 0) { res.Code = (int)rc; res.Error = "WlanGetNetworkBssList " + rc; continue; }
                    int cnt = Marshal.ReadInt32(bl, 4);
                    for (int i = 0; i < cnt; i++) res.Items.Add(Parse(bl + 8 + i * 360, it.Value));
                    WlanFreeMemory(bl);
                }
            }
            finally { WlanCloseHandle(h, IntPtr.Zero); }
            return res;
        }

        static WifiBss Parse(IntPtr e, string ifname)
        {
            var b = new WifiBss { Interface = ifname };
            int ssidLen = Math.Min(Math.Max(Marshal.ReadInt32(e, 0), 0), 32);
            var ssid = new byte[ssidLen]; Marshal.Copy(e + 4, ssid, 0, ssidLen);
            b.Ssid = Encoding.UTF8.GetString(ssid).TrimEnd('\0');
            var mac = new byte[6]; Marshal.Copy(e + 40, mac, 0, 6);
            b.Bssid = BitConverter.ToString(mac).Replace('-', ':');
            int bssType = Marshal.ReadInt32(e, 48);
            b.BssType = bssType == 1 ? "Infrastructure" : bssType == 2 ? "Ad hoc" : "Other";
            int phy = Marshal.ReadInt32(e, 52);
            string pn; b.Phy = PhyNames.TryGetValue(phy, out pn) ? pn : ("type " + phy);
            b.Rssi = Marshal.ReadInt32(e, 56);
            b.Quality = Marshal.ReadInt32(e, 60);
            b.BeaconPeriod = (ushort)Marshal.ReadInt16(e, 66);
            ushort cap = (ushort)Marshal.ReadInt16(e, 88);
            uint freqKHz = (uint)Marshal.ReadInt32(e, 92);
            b.FrequencyMHz = freqKHz / 1000.0;
            int f = (int)Math.Round(b.FrequencyMHz);
            if (f >= 2400 && f < 2500) { b.Band = "2.4 GHz"; b.Channel = f == 2484 ? 14 : (f - 2407) / 5; }
            else if (f >= 5000 && f < 5925) { b.Band = "5 GHz"; b.Channel = (f - 5000) / 5; }
            else if (f >= 5925 && f < 7200) { b.Band = "6 GHz"; b.Channel = (f - 5950) / 5; }
            else b.Band = "?";

            int rateLen = Marshal.ReadInt32(e, 96);
            double maxRate = 0;
            for (int i = 0; i < Math.Min(rateLen / 2, 126); i++)
            {
                double r = ((ushort)Marshal.ReadInt16(e, 100 + i * 2) & 0x7FFF) * 0.5;
                if (r > maxRate) maxRate = r;
            }
            b.MaxBasicRate = maxRate;

            int ieOff = Marshal.ReadInt32(e, 352), ieSize = Marshal.ReadInt32(e, 356);
            var ie = new byte[Math.Max(0, ieSize)];
            if (ieSize > 0) Marshal.Copy(e + ieOff, ie, 0, ieSize);
            b.IeHex = BitConverter.ToString(ie).Replace("-", "");
            ParseIes(b, ie, (cap & 0x10) != 0);
            return b;
        }

        static void ParseIes(WifiBss b, byte[] ie, bool privacy)
        {
            bool rsn = false, wpa1 = false, ht = false, vht = false, he = false, eht = false;
            var akms = new List<int>(); var ciphers = new List<string>();
            int p = 0;
            while (p + 2 <= ie.Length)
            {
                int id = ie[p], len = ie[p + 1];
                if (p + 2 + len > ie.Length) break;
                int d = p + 2;
                switch (id)
                {
                    case 7: if (len >= 2) b.Country = Encoding.ASCII.GetString(ie, d, 2); break;
                    case 45: ht = true; break;
                    case 191: vht = true; break;
                    case 48:
                        rsn = true;
                        try
                        {
                            int q = d + 2 + 4; // version + group cipher
                            int pc = ie[q] | (ie[q + 1] << 8); q += 2;
                            for (int i = 0; i < pc; i++) { ciphers.Add(CipherName(ie[q + 3])); q += 4; }
                            int ac = ie[q] | (ie[q + 1] << 8); q += 2;
                            for (int i = 0; i < ac; i++) { akms.Add(ie[q + 3]); q += 4; }
                        }
                        catch (IndexOutOfRangeException) { }
                        break;
                    case 221:
                        if (len >= 4 && ie[d] == 0x00 && ie[d + 1] == 0x50 && ie[d + 2] == 0xF2 && ie[d + 3] == 1) wpa1 = true;
                        break;
                    case 255:
                        if (len >= 1 && ie[d] == 35) he = true;
                        if (len >= 1 && ie[d] == 108) eht = true;
                        break;
                }
                p = d + len;
            }
            if (eht) b.Phy = "802.11be"; else if (he) b.Phy = "802.11ax";
            else if (vht && b.Phy != "802.11ax") b.Phy = "802.11ac";
            else if (ht && (b.Phy == "802.11g" || b.Phy == "802.11a")) b.Phy = "802.11n";

            if (rsn)
            {
                bool sae = akms.Contains(8) || akms.Contains(24), psk = akms.Contains(2) || akms.Contains(6);
                bool ent = akms.Contains(1) || akms.Contains(5) || akms.Contains(12) || akms.Contains(3);
                bool owe = akms.Contains(18);
                if (owe) b.Security = "OWE (Enhanced Open)";
                else if (ent) b.Security = akms.Contains(12) ? "WPA3-Enterprise 192" : "WPA2-Enterprise";
                else if (sae && psk) b.Security = "WPA2/WPA3-Personal";
                else if (sae) b.Security = "WPA3-Personal";
                else if (psk) b.Security = wpa1 ? "WPA/WPA2-Personal" : "WPA2-Personal";
                else b.Security = "RSN";
            }
            else if (wpa1) b.Security = "WPA-Personal";
            else if (privacy) b.Security = "WEP";
            else b.Security = "Open";
            b.Cipher = ciphers.Count > 0 ? string.Join("/", ciphers) : (wpa1 ? "TKIP" : privacy ? "WEP" : "None");
        }

        static string CipherName(byte t)
        {
            switch (t) { case 1: return "WEP40"; case 2: return "TKIP"; case 4: return "CCMP"; case 5: return "WEP104"; case 8: return "GCMP"; case 9: return "GCMP-256"; case 10: return "CCMP-256"; default: return "suite" + t; }
        }
    }

    // ------------------------------------------------------------------ SMB shares
    public class ShareInfo
    {
        public string Name { get; set; }
        public string Type { get; set; }
        public string Remark { get; set; }
        public bool Hidden { get; set; }
        public string Unc { get; set; }
    }
    public class ServerInfo
    {
        public string Name { get; set; }
        public string Platform { get; set; }
        public string Version { get; set; }
        public string Comment { get; set; }
        public string Roles { get; set; }
    }
    public class NetResult<T>
    {
        public List<T> Items { get; set; }
        public int Code { get; set; }
        public NetResult() { Items = new List<T>(); }
    }

    public static class NetShares
    {
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct SHARE_INFO_1 { public string netname; public uint type; public string remark; }
        [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
        struct SERVER_INFO_101 { public int platform_id; public string name; public int ver_major; public int ver_minor; public uint type; public string comment; }

        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetShareEnum(string server, int level, out IntPtr buf, int prefmax, out int read, out int total, ref int resume);
        [DllImport("netapi32.dll", CharSet = CharSet.Unicode)]
        static extern int NetServerEnum(string server, int level, out IntPtr buf, int prefmax, out int read, out int total, uint type, string domain, IntPtr resume);
        [DllImport("netapi32.dll")] static extern int NetApiBufferFree(IntPtr b);

        public static NetResult<ShareInfo> Shares(string server)
        {
            var res = new NetResult<ShareInfo>();
            IntPtr buf; int read, total, resume = 0;
            string host = string.IsNullOrWhiteSpace(server) ? null : server.Trim().TrimStart('\\');
            res.Code = NetShareEnum(host == null ? null : "\\\\" + host, 1, out buf, -1, out read, out total, ref resume);
            if (res.Code != 0 && res.Code != 234) return res;
            int size = Marshal.SizeOf(typeof(SHARE_INFO_1));
            string disp = host ?? Environment.MachineName;
            for (int i = 0; i < read; i++)
            {
                var s = (SHARE_INFO_1)Marshal.PtrToStructure(buf + i * size, typeof(SHARE_INFO_1));
                uint t = s.type & 0xFF;
                res.Items.Add(new ShareInfo
                {
                    Name = s.netname, Remark = s.remark,
                    Type = t == 0 ? "Disk" : t == 1 ? "Printer" : t == 2 ? "Device" : t == 3 ? "IPC" : "Other",
                    Hidden = (s.type & 0x80000000) != 0 || (s.netname != null && s.netname.EndsWith("$")),
                    Unc = "\\\\" + disp + "\\" + s.netname
                });
            }
            NetApiBufferFree(buf);
            res.Code = 0;
            return res;
        }

        public static NetResult<ServerInfo> Servers(string domain)
        {
            var res = new NetResult<ServerInfo>();
            IntPtr buf; int read, total;
            res.Code = NetServerEnum(null, 101, out buf, -1, out read, out total, 0xFFFFFFFF, string.IsNullOrWhiteSpace(domain) ? null : domain, IntPtr.Zero);
            if (res.Code != 0 && res.Code != 234) return res;
            int size = Marshal.SizeOf(typeof(SERVER_INFO_101));
            for (int i = 0; i < read; i++)
            {
                var s = (SERVER_INFO_101)Marshal.PtrToStructure(buf + i * size, typeof(SERVER_INFO_101));
                var roles = new List<string>();
                if ((s.type & 0x2) != 0) roles.Add("Server");
                if ((s.type & 0x8) != 0) roles.Add("DC");
                if ((s.type & 0x1000) != 0) roles.Add("Windows");
                if ((s.type & 0x200) != 0) roles.Add("Print");
                if ((s.type & 0x40000000) != 0) roles.Add("NAS/Other");
                res.Items.Add(new ServerInfo
                {
                    Name = s.name, Comment = s.comment, Version = s.ver_major + "." + s.ver_minor,
                    Platform = s.platform_id == 500 ? "Windows NT" : s.platform_id == 400 ? "OS/2" : s.platform_id.ToString(),
                    Roles = string.Join(", ", roles)
                });
            }
            NetApiBufferFree(buf);
            res.Code = 0;
            return res;
        }
    }

    // ------------------------------------------------------------------ Sniffer
    public class Conversation
    {
        public long Id { get; set; }
        public string Protocol { get; set; }
        public string AddrA { get; set; }
        public int PortA { get; set; }
        public string AddrB { get; set; }
        public int PortB { get; set; }
        public long Packets { get; set; }
        public long Bytes { get; set; }
        public long DataAtoB { get; set; }
        public long DataBtoA { get; set; }
        public string First { get; set; }
        public string Last { get; set; }
        internal List<Chunk> Chunks = new List<Chunk>();
        internal int Stored;
    }
    public class Chunk
    {
        public bool AtoB { get; set; }
        public string Time { get; set; }
        public string Data { get; set; } // base64
    }
    public class TrafficStat
    {
        public string Protocol { get; set; }
        public string Src { get; set; }
        public string Dst { get; set; }
        public int SrcPort { get; set; }
        public int DstPort { get; set; }
        public long Packets { get; set; }
        public long Bytes { get; set; }
        public long DataBytes { get; set; }
        public string First { get; set; }
        public string Last { get; set; }
        public double DurationSec { get; set; }
        internal DateTime F, L;
    }
    public class DnsEntry
    {
        public long Seq { get; set; }
        public int QueryId { get; set; }
        public string Host { get; set; }
        public string Type { get; set; }
        public string Client { get; set; }
        public string Server { get; set; }
        public string RequestTime { get; set; }
        public string ResponseTime { get; set; }
        public double DurationMs { get; set; }
        public string ResponseCode { get; set; }
        public int Records { get; set; }
        public string Answers { get; set; }
        internal DateTime Req;
    }
    public class HttpEntry
    {
        public long Seq { get; set; }
        public string Client { get; set; }
        public string Server { get; set; }
        public int ServerPort { get; set; }
        public string Method { get; set; }
        public string Host { get; set; }
        public string Path { get; set; }
        public string UserAgent { get; set; }
        public string Referer { get; set; }
        public string Cookie { get; set; }
        public string RequestTime { get; set; }
        public int Status { get; set; }
        public string StatusText { get; set; }
        public string ContentType { get; set; }
        public string ContentLength { get; set; }
        public string ContentEncoding { get; set; }
        public string TransferEncoding { get; set; }
        public string ServerName { get; set; }
        public string Location { get; set; }
        public string ResponseTime { get; set; }
    }
    public class SnifferStatus
    {
        public bool Running { get; set; }
        public string Started { get; set; }
        public long Packets { get; set; }
        public long Bytes { get; set; }
        public int Conversations { get; set; }
        public int DnsQueries { get; set; }
        public int HttpRequests { get; set; }
        public string[] Interfaces { get; set; }
        public string Error { get; set; }
    }

    public static class Sniffer
    {
        const int MaxConvs = 20000, MaxConvBytes = 256 * 1024, MaxList = 20000, MaxStats = 50000;
        static readonly object L = new object();
        static readonly List<Socket> socks = new List<Socket>();
        static volatile bool running;
        static string error;
        static DateTime started;
        static long packets, bytes, convSeq, dnsSeq, httpSeq;
        static readonly List<string> ifaces = new List<string>();
        static readonly Dictionary<string, Conversation> convs = new Dictionary<string, Conversation>();
        static readonly Dictionary<long, Conversation> convById = new Dictionary<long, Conversation>();
        static readonly Dictionary<string, TrafficStat> stats = new Dictionary<string, TrafficStat>();
        static readonly List<DnsEntry> dns = new List<DnsEntry>();
        static readonly Dictionary<string, DnsEntry> dnsPending = new Dictionary<string, DnsEntry>();
        static readonly List<HttpEntry> http = new List<HttpEntry>();
        static readonly Dictionary<string, Queue<HttpEntry>> httpPending = new Dictionary<string, Queue<HttpEntry>>();

        static string Iso(DateTime t) { return t.ToString("yyyy-MM-ddTHH:mm:ss.fff"); }

        public static SnifferStatus Status()
        {
            lock (L) return new SnifferStatus
            {
                Running = running, Started = running ? Iso(started) : null, Packets = packets, Bytes = bytes,
                Conversations = convs.Count, DnsQueries = dns.Count, HttpRequests = http.Count,
                Interfaces = ifaces.ToArray(), Error = error
            };
        }

        public static SnifferStatus Start()
        {
            lock (L)
            {
                if (running) return Status();
                error = null; ifaces.Clear();
                var errs = new List<string>();
                foreach (var ni in NetworkInterface.GetAllNetworkInterfaces())
                {
                    if (ni.OperationalStatus != OperationalStatus.Up || ni.NetworkInterfaceType == NetworkInterfaceType.Loopback) continue;
                    foreach (var ua in ni.GetIPProperties().UnicastAddresses)
                    {
                        if (ua.Address.AddressFamily != AddressFamily.InterNetwork) continue;
                        try
                        {
                            var s = new Socket(AddressFamily.InterNetwork, SocketType.Raw, ProtocolType.IP);
                            s.Bind(new IPEndPoint(ua.Address, 0));
                            s.SetSocketOption(SocketOptionLevel.IP, SocketOptionName.HeaderIncluded, true);
                            s.ReceiveBufferSize = 4 * 1024 * 1024;
                            s.IOControl(IOControlCode.ReceiveAll, new byte[] { 1, 0, 0, 0 }, new byte[4]);
                            socks.Add(s);
                            ifaces.Add(ni.Name + " (" + ua.Address + ")");
                        }
                        catch (Exception ex) { errs.Add(ua.Address + ": " + ex.Message); }
                    }
                }
                if (socks.Count == 0)
                {
                    error = errs.Count > 0 ? string.Join("; ", errs) : "No IPv4 interface available";
                    return Status();
                }
                if (errs.Count > 0) error = string.Join("; ", errs);
                running = true;
                started = DateTime.Now;
                foreach (var s in socks)
                {
                    var sock = s;
                    new Thread(() => Loop(sock)) { IsBackground = true, Name = "veagle-sniff" }.Start();
                }
                return Status();
            }
        }

        public static SnifferStatus Stop()
        {
            lock (L)
            {
                running = false;
                foreach (var s in socks) { try { s.Close(); } catch { } }
                socks.Clear();
                return Status();
            }
        }

        public static void Clear()
        {
            lock (L)
            {
                packets = bytes = 0;
                convs.Clear(); convById.Clear(); stats.Clear(); dns.Clear(); dnsPending.Clear(); http.Clear(); httpPending.Clear();
            }
        }

        static void Loop(Socket s)
        {
            var buf = new byte[65535];
            while (running)
            {
                int n;
                try { n = s.Receive(buf); }
                catch { if (!running) break; Thread.Sleep(10); continue; }
                if (n <= 0) continue;
                try { Process(buf, n, DateTime.Now); } catch { }
            }
        }

        static void Process(byte[] b, int n, DateTime now)
        {
            if (n < 20 || (b[0] >> 4) != 4) return;
            int ihl = (b[0] & 0xF) * 4;
            int total = Math.Min((b[2] << 8) | b[3], n);
            if (total < ihl) return;
            int proto = b[9];
            string src = b[12] + "." + b[13] + "." + b[14] + "." + b[15];
            string dst = b[16] + "." + b[17] + "." + b[18] + "." + b[19];
            int sp = 0, dp = 0, dataOff = ihl, dataLen = 0;
            string pname;
            if (proto == 6 && total >= ihl + 20)
            {
                pname = "TCP";
                sp = (b[ihl] << 8) | b[ihl + 1]; dp = (b[ihl + 2] << 8) | b[ihl + 3];
                int doff = (b[ihl + 12] >> 4) * 4;
                dataOff = ihl + doff; dataLen = Math.Max(0, total - dataOff);
            }
            else if (proto == 17 && total >= ihl + 8)
            {
                pname = "UDP";
                sp = (b[ihl] << 8) | b[ihl + 1]; dp = (b[ihl + 2] << 8) | b[ihl + 3];
                dataOff = ihl + 8; dataLen = Math.Max(0, total - dataOff);
            }
            else
            {
                pname = proto == 1 ? "ICMP" : proto == 2 ? "IGMP" : proto == 47 ? "GRE" : proto == 50 ? "ESP" : "IP/" + proto;
                dataOff = ihl; dataLen = total - ihl;
            }

            lock (L)
            {
                packets++; bytes += total;

                // traffic stats
                string sk = pname + "|" + src + "|" + dst + "|" + sp + "|" + dp;
                TrafficStat st;
                if (!stats.TryGetValue(sk, out st) && stats.Count < MaxStats)
                {
                    st = new TrafficStat { Protocol = pname, Src = src, Dst = dst, SrcPort = sp, DstPort = dp, F = now };
                    stats[sk] = st;
                }
                if (st != null) { st.Packets++; st.Bytes += total; st.DataBytes += dataLen; st.L = now; }

                // conversations
                string e1 = src + ":" + sp, e2 = dst + ":" + dp;
                string ck = pname + "|" + (string.CompareOrdinal(e1, e2) < 0 ? e1 + "|" + e2 : e2 + "|" + e1);
                Conversation c;
                if (!convs.TryGetValue(ck, out c) && convs.Count < MaxConvs)
                {
                    c = new Conversation { Id = ++convSeq, Protocol = pname, AddrA = src, PortA = sp, AddrB = dst, PortB = dp, First = Iso(now) };
                    convs[ck] = c; convById[c.Id] = c;
                }
                if (c != null)
                {
                    bool ab = c.AddrA == src && c.PortA == sp;
                    c.Packets++; c.Bytes += total; c.Last = Iso(now);
                    if (dataLen > 0 && (proto == 6 || proto == 17))
                    {
                        if (ab) c.DataAtoB += dataLen; else c.DataBtoA += dataLen;
                        int keep = Math.Min(dataLen, MaxConvBytes - c.Stored);
                        if (keep > 0)
                        {
                            c.Chunks.Add(new Chunk { AtoB = ab, Time = Iso(now), Data = Convert.ToBase64String(b, dataOff, keep) });
                            c.Stored += keep;
                        }
                    }
                }

                if (proto == 17 && (sp == 53 || dp == 53) && dataLen >= 12) ParseDns(b, dataOff, dataLen, src, sp, dst, dp, now);
                if (proto == 6 && dataLen > 12) ParseHttp(b, dataOff, dataLen, src, sp, dst, dp, now);
            }
        }

        // ----- DNS
        static string TypeName(int t)
        {
            switch (t) { case 1: return "A"; case 2: return "NS"; case 5: return "CNAME"; case 6: return "SOA"; case 12: return "PTR"; case 15: return "MX"; case 16: return "TXT"; case 28: return "AAAA"; case 33: return "SRV"; case 64: return "SVCB"; case 65: return "HTTPS"; case 255: return "ANY"; default: return "TYPE" + t; }
        }
        static string RcodeName(int r)
        {
            switch (r) { case 0: return "Ok"; case 1: return "Format error"; case 2: return "Server failure"; case 3: return "Name error"; case 4: return "Not implemented"; case 5: return "Refused"; default: return "RCODE " + r; }
        }

        static string ReadName(byte[] b, int msg, int end, ref int p)
        {
            var sb = new StringBuilder(); int pos = p, jumps = 0; bool jumped = false;
            while (true)
            {
                if (pos >= end) return null;
                int l = b[pos];
                if (l == 0) { pos++; break; }
                if ((l & 0xC0) == 0xC0)
                {
                    if (pos + 1 >= end) return null;
                    int ptr = ((l & 0x3F) << 8) | b[pos + 1];
                    if (!jumped) { p = pos + 2; jumped = true; }
                    pos = msg + ptr;
                    if (++jumps > 30) return null;
                    continue;
                }
                pos++;
                if (pos + l > end) return null;
                if (sb.Length > 0) sb.Append('.');
                sb.Append(Encoding.ASCII.GetString(b, pos, l));
                pos += l;
            }
            if (!jumped) p = pos;
            return sb.Length == 0 ? "." : sb.ToString();
        }

        static void ParseDns(byte[] b, int off, int len, string src, int sp, string dst, int dp, DateTime now)
        {
            int end = off + len;
            int id = (b[off] << 8) | b[off + 1];
            int flags = (b[off + 2] << 8) | b[off + 3];
            bool qr = (flags & 0x8000) != 0;
            int qd = (b[off + 4] << 8) | b[off + 5], an = (b[off + 6] << 8) | b[off + 7];
            if (qd < 1) return;
            int p = off + 12;
            string name = ReadName(b, off, end, ref p);
            if (name == null || p + 4 > end) return;
            int qtype = (b[p] << 8) | b[p + 1]; p += 4;
            for (int i = 1; i < qd; i++) { if (ReadName(b, off, end, ref p) == null) return; p += 4; }

            if (!qr)
            {
                var e = new DnsEntry { Seq = ++dnsSeq, QueryId = id, Host = name, Type = TypeName(qtype), Client = src + ":" + sp, Server = dst, RequestTime = Iso(now), Req = now };
                if (dns.Count >= MaxList) dns.RemoveAt(0);
                dns.Add(e);
                dnsPending[id + "|" + name + "|" + src + ":" + sp] = e;
                if (dnsPending.Count > 5000) dnsPending.Clear();
                return;
            }
            string key = id + "|" + name + "|" + dst + ":" + dp;
            DnsEntry r;
            if (dnsPending.TryGetValue(key, out r)) dnsPending.Remove(key);
            else
            {
                r = new DnsEntry { Seq = ++dnsSeq, QueryId = id, Host = name, Type = TypeName(qtype), Client = dst + ":" + dp, Server = src };
                if (dns.Count >= MaxList) dns.RemoveAt(0);
                dns.Add(r);
            }
            r.ResponseTime = Iso(now);
            if (r.RequestTime != null) r.DurationMs = Math.Round((now - r.Req).TotalMilliseconds, 1);
            r.ResponseCode = RcodeName(flags & 0xF);
            r.Records = an;
            var answers = new List<string>();
            for (int i = 0; i < an && p < end; i++)
            {
                if (ReadName(b, off, end, ref p) == null || p + 10 > end) break;
                int t = (b[p] << 8) | b[p + 1];
                int rdlen = (b[p + 8] << 8) | b[p + 9];
                p += 10;
                if (p + rdlen > end) break;
                int q = p;
                string v;
                if (t == 1 && rdlen == 4) v = b[q] + "." + b[q + 1] + "." + b[q + 2] + "." + b[q + 3];
                else if (t == 28 && rdlen == 16) { var a = new byte[16]; Array.Copy(b, q, a, 0, 16); v = new IPAddress(a).ToString(); }
                else if (t == 5 || t == 12 || t == 2) v = ReadName(b, off, end, ref q);
                else if (t == 15 && rdlen > 2) { q += 2; v = ReadName(b, off, end, ref q); }
                else if (t == 16 && rdlen > 1) v = Encoding.ASCII.GetString(b, p + 1, Math.Min(b[p], rdlen - 1));
                else v = "(" + rdlen + " bytes)";
                answers.Add(TypeName(t) + " " + v);
                p += rdlen;
            }
            r.Answers = string.Join(", ", answers);
        }

        // ----- HTTP
        static readonly string[] Methods = { "GET ", "POST ", "HEAD ", "PUT ", "DELETE ", "OPTIONS ", "PATCH ", "CONNECT " };

        static Dictionary<string, string> Headers(string text, out string firstLine)
        {
            var h = new Dictionary<string, string>(StringComparer.OrdinalIgnoreCase);
            int hdrEnd = text.IndexOf("\r\n\r\n", StringComparison.Ordinal);
            if (hdrEnd < 0) hdrEnd = text.Length;
            var lines = text.Substring(0, hdrEnd).Split(new[] { "\r\n" }, StringSplitOptions.None);
            firstLine = lines[0];
            for (int i = 1; i < lines.Length; i++)
            {
                int c = lines[i].IndexOf(':');
                if (c > 0) h[lines[i].Substring(0, c).Trim()] = lines[i].Substring(c + 1).Trim();
            }
            return h;
        }
        static string G(Dictionary<string, string> h, string k) { string v; return h.TryGetValue(k, out v) ? v : null; }

        static void ParseHttp(byte[] b, int off, int len, string src, int sp, string dst, int dp, DateTime now)
        {
            int peek = Math.Min(len, 8);
            string start = Encoding.ASCII.GetString(b, off, peek);
            bool isReq = false;
            foreach (var m in Methods) if (start.StartsWith(m, StringComparison.Ordinal)) { isReq = true; break; }
            bool isResp = start.StartsWith("HTTP/1.", StringComparison.Ordinal);
            if (!isReq && !isResp) return;
            string text = Encoding.ASCII.GetString(b, off, Math.Min(len, 8192));
            string first;
            var h = Headers(text, out first);
            if (isReq)
            {
                var parts = first.Split(' ');
                if (parts.Length < 3 || !parts[parts.Length - 1].StartsWith("HTTP/", StringComparison.Ordinal)) return;
                var e = new HttpEntry
                {
                    Seq = ++httpSeq, Client = src + ":" + sp, Server = dst, ServerPort = dp, Method = parts[0], Path = parts[1],
                    Host = G(h, "Host"), UserAgent = G(h, "User-Agent"), Referer = G(h, "Referer"), Cookie = G(h, "Cookie"), RequestTime = Iso(now)
                };
                if (http.Count >= MaxList) http.RemoveAt(0);
                http.Add(e);
                string k = src + ":" + sp + "|" + dst + ":" + dp;
                Queue<HttpEntry> q;
                if (!httpPending.TryGetValue(k, out q)) { q = new Queue<HttpEntry>(); httpPending[k] = q; }
                q.Enqueue(e);
                if (httpPending.Count > 5000) httpPending.Clear();
            }
            else
            {
                string k = dst + ":" + dp + "|" + src + ":" + sp;
                Queue<HttpEntry> q;
                if (!httpPending.TryGetValue(k, out q) || q.Count == 0) return;
                var e = q.Dequeue();
                var parts = first.Split(new[] { ' ' }, 3);
                int code; if (parts.Length > 1 && int.TryParse(parts[1], out code)) e.Status = code;
                e.StatusText = parts.Length > 2 ? parts[2] : null;
                e.ContentType = G(h, "Content-Type"); e.ContentLength = G(h, "Content-Length");
                e.ContentEncoding = G(h, "Content-Encoding"); e.TransferEncoding = G(h, "Transfer-Encoding");
                e.ServerName = G(h, "Server"); e.Location = G(h, "Location"); e.ResponseTime = Iso(now);
            }
        }

        // ----- read APIs
        public static List<Conversation> Conversations()
        {
            lock (L) return new List<Conversation>(convs.Values);
        }
        public static List<Chunk> ConversationData(long id)
        {
            lock (L) { Conversation c; return convById.TryGetValue(id, out c) ? new List<Chunk>(c.Chunks) : new List<Chunk>(); }
        }
        public static List<TrafficStat> Stats()
        {
            lock (L)
            {
                var l = new List<TrafficStat>(stats.Values);
                foreach (var s in l) { s.First = Iso(s.F); s.Last = Iso(s.L); s.DurationSec = Math.Round((s.L - s.F).TotalSeconds, 3); }
                return l;
            }
        }
        public static List<DnsEntry> Dns(long since)
        {
            lock (L) { var l = new List<DnsEntry>(); foreach (var d in dns) if (d.Seq > since || d.ResponseTime == null || true) l.Add(d); return l; }
        }
        public static List<HttpEntry> Http()
        {
            lock (L) return new List<HttpEntry>(http);
        }
    }
}
