// Veagle Core: το μικρό εικονίδιο δίπλα στο ρολόι.
//   NexusTray.exe --nexus <pid>   όσο είναι ανοιχτό το Veagle Core: Άνοιγμα και Έξοδος
//   NexusTray.exe --background    βοηθός: ειδοποιεί για χώρο, Λήψεις και αντίγραφο ασφαλείας
// Δεν αλλάζει, δεν σβήνει και δεν στέλνει τίποτα. Χτίζεται με το csc που έχουν τα Windows (C# 5, .NET Framework 4).
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.Drawing;
using System.Globalization;
using System.IO;
using System.Net;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Windows.Forms;

[assembly: AssemblyTitle("Veagle Core")]
[assembly: AssemblyProduct("Veagle Core")]
[assembly: AssemblyCompany("VEAGLE - ferelis.gr")]
[assembly: AssemblyDescription("Εικονίδιο του Veagle Core δίπλα στο ρολόι")]

static class Program
{
    [STAThread]
    static int Main(string[] args)
    {
        if (Array.IndexOf(args, "--explorer") >= 0) return Explorer.Print();
        bool background = Array.IndexOf(args, "--background") >= 0;
        int at = Array.IndexOf(args, "--nexus"), pid = 0;
        if (at >= 0 && at + 1 < args.Length) int.TryParse(args[at + 1], out pid);
        if (!background && pid == 0) return 2;
        bool first;
        // Φτιάχνονται πριν από το Mutex: όποιος μας δει, μπορεί αμέσως να μας πει να κλείσουμε.
        using (var stop = new EventWaitHandle(false, EventResetMode.AutoReset, Names.Make("Stop")))
        using (var note = new EventWaitHandle(false, EventResetMode.AutoReset, Names.Make("Note")))
        using (var only = new Mutex(true, Names.Make("Tray"), out first))
        {
            if (!first) return 0;  // υπάρχει ήδη εικονίδιο
            Application.EnableVisualStyles();
            using (var tray = new Tray(background, pid, stop, note)) Application.Run(tray);
            GC.KeepAlive(only);
        }
        return 0;
    }
}

// Ο browser δεν λέει πού βρίσκεται ό,τι σέρνεις μέσα του. Τα ανοιχτά παράθυρα των Windows όμως ξέρουν τι είναι διαλεγμένο.
static class Explorer
{
    public static int Print()
    {
        var lines = new StringBuilder();
        dynamic shell = Activator.CreateInstance(Type.GetTypeFromProgID("Shell.Application"));
        foreach (dynamic window in shell.Windows())
        {
            try
            {
                dynamic view = window.Document;
                lines.Append("W\t").Append((string)view.Folder.Self.Path).Append('\n');
                foreach (dynamic item in view.SelectedItems()) lines.Append("S\t").Append((string)item.Path).Append('\n');
            }
            catch (Exception) { }  // παράθυρο που δεν είναι φάκελος, ή έκλεισε τώρα
        }
        byte[] data = Encoding.UTF8.GetBytes(lines.ToString());
        using (var output = Console.OpenStandardOutput()) output.Write(data, 0, data.Length);
        return 0;
    }
}

static class Names
{
    public static readonly string Data = Environment.GetEnvironmentVariable("NEXUS_DATA")
        ?? Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData), "VeagleNexus");

    // Το όνομα εξαρτάται από τον φάκελο δεδομένων, ώστε οι δοκιμές να μην πειράζουν το κανονικό.
    public static string Make(string what)
    {
        uint hash = 2166136261;
        foreach (byte raw in Encoding.UTF8.GetBytes(Data)) { byte b = raw >= 65 && raw <= 90 ? (byte)(raw + 32) : raw; hash ^= b; hash *= 16777619; }
        return "Local\\VeagleNexus" + what + hash.ToString("x8");
    }

    // Ό,τι διάλεξε ο χρήστης στο Veagle Core, αλλιώς ελληνικά μόνο αν τα Windows είναι ή γράφουν στα ελληνικά. Ίδιο με το core/lang.py.
    public static string T(string greek, string english)
    {
        string choice = Environment.GetEnvironmentVariable("NEXUS_LANG") ?? "";
        try { if (choice == "") choice = File.ReadAllText(Path.Combine(Data, "language.txt")).Trim(); }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        if (choice != "el" && choice != "en")
            choice = CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "el" || CultureInfo.CurrentCulture.TwoLetterISOLanguageName == "el" ? "el" : "en";
        return choice == "en" ? english : greek;
    }

    public static CultureInfo Culture { get { return new CultureInfo(T("el-GR", "en-GB")); } }

    public static Dictionary<string, string> Read(string file)
    {
        var map = new Dictionary<string, string>();
        try
        {
            foreach (string line in File.ReadAllLines(Path.Combine(Data, file), Encoding.UTF8))
            {
                int i = line.IndexOf('=');
                if (i > 0) map[line.Substring(0, i)] = line.Substring(i + 1);
            }
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
        return map;
    }

    public static string Get(this Dictionary<string, string> map, string key)
    {
        string value;
        return map.TryGetValue(key, out value) ? value : "";
    }
}

class Tray : ApplicationContext
{
    const int Every = 30 * 60 * 1000;
    static readonly CultureInfo Plain = CultureInfo.InvariantCulture;
    readonly bool background;
    readonly int nexus;
    readonly NotifyIcon icon = new NotifyIcon();
    readonly SynchronizationContext ui;
    readonly ToolStripMenuItem state = new ToolStripMenuItem { Enabled = false }, usage = new ToolStripMenuItem { Enabled = false },
        pause = new ToolStripMenuItem(), quit = new ToolStripMenuItem(), close = new ToolStripMenuItem(), open = new ToolStripMenuItem();
    readonly DateTime started = DateTime.UtcNow;
    System.Threading.Timer tick, settle;
    FileSystemWatcher watcher;
    IntPtr job;
    bool paused;
    Action onBalloon;

    public Tray(bool background, int nexus, WaitHandle stop, WaitHandle note)
    {
        this.background = background;
        this.nexus = nexus;
        var menu = new ContextMenuStrip();
        ui = SynchronizationContext.Current ?? new WindowsFormsSynchronizationContext();
        open.Click += delegate { Open(""); };
        open.Font = new Font(open.Font, FontStyle.Bold);
        pause.Click += delegate { paused = !paused; };
        quit.Click += delegate { Quit(); };
        close.Click += delegate { ExitThread(); };
        menu.Items.Add(open);
        menu.Items.Add(new ToolStripSeparator());
        if (background) menu.Items.AddRange(new ToolStripItem[] { state, usage, pause, new ToolStripSeparator() });
        menu.Items.Add(quit);
        if (background) menu.Items.Add(close);
        menu.Opening += delegate { Refresh(); };
        icon.ContextMenuStrip = menu;
        icon.Icon = new Icon(Assembly.GetExecutingAssembly().GetManifestResourceStream("veagle.ico"), SystemInformation.SmallIconSize);  // το σχέδιο που ταιριάζει στο μέγεθος της μπάρας
        Refresh();
        icon.MouseMove += delegate { Title(); };  // η γλώσσα μπορεί να άλλαξε στο μεταξύ
        icon.MouseClick += delegate(object s, MouseEventArgs e) { if (e.Button == MouseButtons.Left) Open(""); };
        icon.BalloonTipClicked += delegate { if (onBalloon != null) onBalloon(); };
        icon.Visible = true;

        ThreadPool.RegisterWaitForSingleObject(stop, delegate { ui.Post(delegate { ExitThread(); }, null); }, null, -1, true);
        ThreadPool.RegisterWaitForSingleObject(note, delegate { ui.Post(delegate { Say(Names.Read("session.txt").Get("note"), delegate { Open(""); }); }, null); }, null, -1, false);
        if (background) StartBackground();
        else
        {
            try
            {
                var p = Process.GetProcessById(nexus);
                p.EnableRaisingEvents = true;
                p.Exited += delegate { ui.Post(delegate { ExitThread(); }, null); };
                if (p.HasExited) ui.Post(delegate { ExitThread(); }, null);
            }
            catch (ArgumentException) { ui.Post(delegate { ExitThread(); }, null); }
        }
        if (Once("hello" + (background ? "-background" : "")))
            Say(Names.T("Είμαι εδώ, δίπλα στο ρολόι. Αν δεν με βλέπεις, πάτα το βελάκι ^. Με δεξί κλικ βρίσκεις την Έξοδο.", "I am here, next to the clock. If you don't see me, press the arrow ^. Right-click to find Exit."), delegate { Open(""); });
    }

    // ---------------------------------------------------------------- Veagle Core
    static bool Session(out string url)
    {
        var session = Names.Read("session.txt");
        url = session.Get("url");
        int pid;
        if (!int.TryParse(session.Get("pid"), out pid) || !Regex.IsMatch(url, @"^http://127\.0\.0\.1:\d+/[\w-]+/$")) return false;
        try { using (var p = Process.GetProcessById(pid)) return !p.HasExited; }
        catch (ArgumentException) { return false; }
        catch (System.ComponentModel.Win32Exception) { return false; }
    }

    void Open(string page)
    {
        string url;
        try
        {
            if (Session(out url)) { Process.Start(url + (page == "" ? "" : "#" + page)); return; }
            string exe = Names.Read("agent.txt").Get("exe");
            if (exe != "" && File.Exists(exe)) { Process.Start(exe, page == "" ? "" : "--page " + page); return; }
        }
        catch (System.ComponentModel.Win32Exception) { }
        Say(Names.T("Δεν βρίσκω το Veagle Core. Ίσως μετακινήθηκε. Άνοιξέ το μία φορά εσύ και θα το θυμάμαι.", "I can't find Veagle Core. It may have been moved. Open it once yourself and I will remember it."), null);
    }

    void Quit()
    {
        string url;
        if (!Session(out url)) return;
        ThreadPool.QueueUserWorkItem(delegate
        {
            string problem = null;
            try
            {
                var request = (HttpWebRequest)WebRequest.Create(url + "api/quit");
                request.Method = "POST";
                request.Proxy = null;
                request.Timeout = 5000;
                using (var body = request.GetRequestStream()) body.Write(new byte[] { 123, 125 }, 0, 2);
                using (request.GetResponse()) { }
            }
            catch (WebException error)
            {
                problem = Names.T("Το Veagle Core δεν απαντά.", "Veagle Core is not responding.");
                if (error.Response != null)
                    using (var reader = new StreamReader(error.Response.GetResponseStream(), Encoding.UTF8))
                    {
                        var match = Regex.Match(reader.ReadToEnd(), "\"error\": \"([^\"]+)\"");
                        if (match.Success) problem = match.Groups[1].Value;
                    }
            }
            if (problem != null) ui.Post(delegate { Say(problem, delegate { Open(""); }); }, null);
        });
    }

    // ---------------------------------------------------------------- ειδοποιήσεις
    void Say(string text, Action click)
    {
        if (string.IsNullOrEmpty(text)) return;
        onBalloon = click;
        icon.ShowBalloonTip(10000, "Veagle Core", text, ToolTipIcon.None);
    }

    static bool Once(string key)
    {
        return !File.Exists(StateFile(key)) && Mark(key, "1");
    }

    static string StateFile(string key) { return Path.Combine(Names.Data, "agent-" + key + ".txt"); }

    static bool Mark(string key, string value)
    {
        try { Directory.CreateDirectory(Names.Data); File.WriteAllText(StateFile(key), value); return true; }
        catch (IOException) { return false; }
        catch (UnauthorizedAccessException) { return false; }
    }

    static double DaysSince(string key)
    {
        try { return File.Exists(StateFile(key)) ? (DateTime.UtcNow - File.GetLastWriteTimeUtc(StateFile(key))).TotalDays : 9999; }
        catch (IOException) { return 0; }
    }

    // ---------------------------------------------------------------- βοηθός
    void StartBackground()
    {
        Limits();
        var settings = Names.Read("agent.txt");
        if (settings.Get("downloads") == "1") WatchDownloads();
        tick = new System.Threading.Timer(delegate { Check(); }, null, 60 * 1000, Every);
    }

    // Διαβάζει ξανά τις ρυθμίσεις κάθε φορά. Δεν ενοχλεί σε παιχνίδι ή παρουσίαση, ούτε με μπαταρία.
    void Check()
    {
        try
        {
            WriteUsage();
            if (paused || SystemInformation.PowerStatus.PowerLineStatus == PowerLineStatus.Offline || Busy()) return;
            var settings = Names.Read("agent.txt");
            if (settings.Get("disk") == "1" && CheckDisk()) return;  // μία ειδοποίηση τη φορά
            if (settings.Get("backup") == "1") CheckBackup(settings.Get("backup_last"));
        }
        catch (Exception error) { Mark("error", error.ToString()); }
    }

    bool CheckDisk()
    {
        foreach (DriveInfo drive in DriveInfo.GetDrives())
        {
            if (drive.DriveType != DriveType.Fixed || !drive.IsReady || drive.TotalSize < 16L << 30) continue;
            double percent = 100.0 * drive.AvailableFreeSpace / drive.TotalSize;
            string key = "disk-" + drive.Name[0];
            if (percent >= 10 || drive.AvailableFreeSpace > 100L << 30 || DaysSince(key) < 1) continue;
            Mark(key, "1");
            string text = string.Format(Names.Culture, Names.T("Ο δίσκος {0}: γεμίζει. Έχει ελεύθερα {1:0.#} GB ({2:0}%). Πάτα εδώ για να δεις τι πιάνει χώρο.", "Disk {0}: is filling up. It has {1:0.#} GB free ({2:0}%). Click here to see what takes up space."),
                drive.Name[0], drive.AvailableFreeSpace / 1073741824.0, percent);
            ui.Post(delegate { Say(text, delegate { Open("space"); }); }, null);
            return true;
        }
        return false;
    }

    void CheckBackup(string last)
    {
        DateTime when;
        if (!DateTime.TryParse(last, Plain, DateTimeStyles.AssumeLocal, out when)) return;
        int days = (int)(DateTime.Now - when).TotalDays;
        if (days < 14 || DaysSince("backup") < 7) return;
        Mark("backup", "1");
        ui.Post(delegate { Say(string.Format(Names.T("Έχεις {0} ημέρες να ενημερώσεις το αντίγραφο ασφαλείας. Πάτα εδώ για να το κάνεις.", "You have not updated your backup for {0} days. Click here to do it."), days), delegate { Open("backup"); }); }, null);
    }

    void WatchDownloads()
    {
        IntPtr raw;
        if (SHGetKnownFolderPath(new Guid("374DE290-123F-4565-9164-39C4925E467B"), 0, IntPtr.Zero, out raw) != 0) return;
        string folder = Environment.GetEnvironmentVariable("NEXUS_DOWNLOADS") ?? Marshal.PtrToStringUni(raw);
        Marshal.FreeCoTaskMem(raw);
        if (!Directory.Exists(folder)) return;
        settle = new System.Threading.Timer(delegate { CountDownloads(folder); }, null, -1, -1);
        int wait = Environment.GetEnvironmentVariable("NEXUS_DOWNLOADS") == null ? 60 * 1000 : 1000;
        watcher = new FileSystemWatcher(folder) { NotifyFilter = NotifyFilters.FileName, InternalBufferSize = 4096 };
        FileSystemEventHandler wake = delegate { settle.Change(wait, -1); };  // μετράει μία φορά, όταν ησυχάσει ο φάκελος
        watcher.Created += wake;
        watcher.Renamed += delegate { settle.Change(wait, -1); };
        watcher.Error += delegate { settle.Change(wait, -1); };
        watcher.EnableRaisingEvents = true;
    }

    void CountDownloads(string folder)
    {
        try
        {
            if (paused || Busy() || Names.Read("agent.txt").Get("downloads") != "1" || DaysSince("downloads") < 1) return;
            int count = 0;
            foreach (FileInfo file in new DirectoryInfo(folder).EnumerateFiles())
                if ((file.Attributes & (FileAttributes.Hidden | FileAttributes.System)) == 0
                    && !Regex.IsMatch(file.Extension, @"^\.(crdownload|part|partial|tmp|download|lnk|url)$", RegexOptions.IgnoreCase)) count++;
            if (count < 20) return;
            Mark("downloads", count.ToString(Plain));
            ui.Post(delegate { Say(string.Format(Names.T("Οι Λήψεις έχουν {0} αρχεία. Να τις συμμαζέψουμε; Θα δεις πρώτα τι θα γίνει.", "Downloads has {0} files. Shall we tidy it up? You will first see what will happen."), count), delegate { Open("tool/sort_by_type"); }); }, null);
        }
        catch (IOException) { }
        catch (UnauthorizedAccessException) { }
    }

    static bool Busy()
    {
        int now;
        return SHQueryUserNotificationState(out now) == 0 && (now == 2 || now == 3 || now == 4);  // πλήρης οθόνη, παιχνίδι, παρουσίαση
    }

    // ---------------------------------------------------------------- κατανάλωση
    void Title()
    {
        string text = background ? Names.T("Veagle Core, βοηθός", "Veagle Core, helper") : Names.T("Veagle Core, είναι ανοιχτό", "Veagle Core, open");
        if (icon.Text != text) icon.Text = text;
    }

    void Refresh()
    {
        Title();
        open.Text = Names.T("Άνοιγμα του Veagle Core", "Open Veagle Core");
        quit.Text = Names.T("Έξοδος από το Veagle Core", "Exit Veagle Core");
        close.Text = Names.T("Κλείσιμο του βοηθού", "Close the helper");
        string url;
        quit.Visible = Session(out url);
        pause.Text = paused ? Names.T("Συνέχισε τους ελέγχους", "Resume the checks") : Names.T("Παύση των ελέγχων", "Pause the checks");
        state.Text = paused ? Names.T("Οι έλεγχοι είναι σε παύση", "The checks are paused") : Names.T("Ελέγχει κάθε 30 λεπτά", "Checks every 30 minutes");
        using (var me = Process.GetCurrentProcess())
            usage.Text = string.Format(Names.Culture, Names.T("Πιάνει {0:0} MB μνήμη, {1:0.00}% επεξεργαστή", "Uses {0:0} MB memory, {1:0.00}% processor"), me.PrivateMemorySize64 / 1048576.0,
                100 * me.TotalProcessorTime.TotalSeconds / Math.Max(1, (DateTime.UtcNow - started).TotalSeconds) / Environment.ProcessorCount);
    }

    void WriteUsage()
    {
        string path = Path.Combine(Names.Data, "agent-usage.csv");
        using (var me = Process.GetCurrentProcess())
        {
            if (File.Exists(path) && new FileInfo(path).Length > 200000) File.Delete(path);
            File.AppendAllText(path, string.Format(Plain, "{0:s},{1},{2:0.0},{3:0.0},{4:0.00},{5}\r\n", DateTime.Now, me.Id,
                me.PrivateMemorySize64 / 1048576.0, me.WorkingSet64 / 1048576.0, me.TotalProcessorTime.TotalSeconds, Environment.ProcessorCount));
        }
    }

    // Όρια που επιβάλλουν τα Windows: χαμηλή προτεραιότητα, έως 5% επεξεργαστή, έως 150 MB μνήμη.
    void Limits()
    {
        using (var me = Process.GetCurrentProcess())
        {
            me.PriorityClass = ProcessPriorityClass.BelowNormal;
            var eco = new Throttle { Version = 1, Control = 1, State = 1 };
            SetProcessInformation(me.Handle, 4, ref eco, Marshal.SizeOf(typeof(Throttle)));
            job = CreateJobObject(IntPtr.Zero, null);
            var cpu = new CpuRate { Flags = 1 | 4, Rate = 500 };
            SetInformationJobObject(job, 15, ref cpu, Marshal.SizeOf(typeof(CpuRate)));
            var memory = new Extended();
            memory.Flags = 0x100;
            memory.ProcessMemory = (UIntPtr)(150u << 20);
            SetInformationJobObject(job, 9, ref memory, Marshal.SizeOf(typeof(Extended)));
            // Ό,τι ανοίγει ο βοηθός (Veagle Core, browser) δεν πρέπει να κληρονομεί τα όρια.
            memory.Flags |= 0x1000;
            SetInformationJobObject(job, 9, ref memory, Marshal.SizeOf(typeof(Extended)));
            AssignProcessToJobObject(job, me.Handle);
        }
    }

    protected override void ExitThreadCore()
    {
        icon.Visible = false;
        base.ExitThreadCore();
    }

    protected override void Dispose(bool disposing)
    {
        if (disposing)
        {
            if (tick != null) tick.Dispose();
            if (watcher != null) watcher.Dispose();
            if (settle != null) settle.Dispose();
            icon.Dispose();
        }
        base.Dispose(disposing);
    }

    [StructLayout(LayoutKind.Sequential)]
    struct Throttle { public uint Version, Control, State; }
    [StructLayout(LayoutKind.Sequential)]
    struct CpuRate { public uint Flags, Rate; }
    [StructLayout(LayoutKind.Sequential)]
    struct Extended
    {
        public long ProcessTime, JobTime;
        public uint Flags;
        public UIntPtr MinSet, MaxSet;
        public uint Active;
        public UIntPtr Affinity;
        public uint Priority, Scheduling;
        public ulong Io1, Io2, Io3, Io4, Io5, Io6;
        public UIntPtr ProcessMemory, JobMemory, PeakProcess, PeakJob;
    }
    [DllImport("shell32.dll")]
    static extern int SHQueryUserNotificationState(out int state);
    [DllImport("shell32.dll")]
    static extern int SHGetKnownFolderPath([MarshalAs(UnmanagedType.LPStruct)] Guid id, uint flags, IntPtr token, out IntPtr path);
    [DllImport("kernel32.dll")]
    static extern bool SetProcessInformation(IntPtr process, int kind, ref Throttle info, int size);
    [DllImport("kernel32.dll", CharSet = CharSet.Unicode)]
    static extern IntPtr CreateJobObject(IntPtr security, string name);
    [DllImport("kernel32.dll")]
    static extern bool SetInformationJobObject(IntPtr job, int kind, ref CpuRate info, int size);
    [DllImport("kernel32.dll")]
    static extern bool SetInformationJobObject(IntPtr job, int kind, ref Extended info, int size);
    [DllImport("kernel32.dll")]
    static extern bool AssignProcessToJobObject(IntPtr job, IntPtr process);
}
