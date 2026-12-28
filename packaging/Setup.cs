// Offline, per-user installation. Never writes to a profile or the Store package.
using System;
using System.Collections.Generic;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Linq;
using System.Reflection;
using System.Security.Cryptography;
using System.Security.Principal;
using System.Text;
using System.Text.RegularExpressions;
using System.Threading;
using System.Threading.Tasks;
using System.Windows;
using System.Windows.Controls;
using System.Windows.Markup;
using System.Windows.Media.Imaging;

internal static class Setup
{
    const string Manager = "Codex Profile Manager.exe";
    const string Smart = "ChatGPT Smart.exe";
    static readonly string Root = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
                                                @"Programs\CodexProfileManager");
    static readonly string Current = Path.Combine(Root, "current.txt");

    static Stream Resource(string name)
    {
        return Assembly.GetExecutingAssembly().GetManifestResourceStream(name);
    }

    static string Hash(Stream stream)
    {
        using (var sha = SHA256.Create())
            return BitConverter.ToString(sha.ComputeHash(stream)).Replace("-", "").ToLowerInvariant();
    }

    static void CheckPath(string path)
    {
        if ((File.GetAttributes(path) & FileAttributes.ReparsePoint) != 0)
            throw new IOException("A linked installation path cannot be used.");
    }

    static void CheckRoot()
    {
        if (new WindowsPrincipal(WindowsIdentity.GetCurrent()).IsInRole(WindowsBuiltInRole.Administrator))
            throw new InvalidOperationException("Run Setup as a standard user, without administrator elevation.");
        Directory.CreateDirectory(Path.GetDirectoryName(Root));
        CheckPath(Path.GetDirectoryName(Root));
        Directory.CreateDirectory(Root);
        CheckPath(Root);
        if (File.Exists(Current)) {
            CheckPath(Current);
            if (Regex.IsMatch(File.ReadAllText(Current).Trim(), @"\Aapp-[a-f0-9]{16}\z")) return;
        }
        if (Directory.EnumerateFileSystemEntries(Root).Any())
            throw new IOException("Unrecognized installation folder. No files replaced.\n" + Root);
    }

    static void Publish(string dest, Action<Stream> write)
    {
        string path = Path.Combine(Root, Guid.NewGuid().ToString("N") + ".tmp");
        using (var output = new FileStream(path, FileMode.CreateNew, FileAccess.Write)) write(output);
        if (File.Exists(dest)) {
            CheckPath(dest);
            File.Replace(path, dest, null);
        } else File.Move(path, dest);
    }

    static void Shortcuts(string app)
    {
        var info = new ProcessStartInfo {
            FileName = Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe"),
            Arguments = "-NoLogo -NoProfile -NonInteractive -STA -ExecutionPolicy RemoteSigned -File \"" +
                        Path.Combine(app, "Smart-Shortcuts.ps1") + "\" -Install",
            UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = app, RedirectStandardError = true
        };
        using (var p = Process.Start(info)) {
            string error = p.StandardError.ReadToEnd();
            p.WaitForExit();
            if (p.ExitCode != 0) throw new IOException("Could not create shortcuts.\n" + error);
        }
    }

    static void Deploy(bool verifyOnly)
    {
        using (var payload = Resource("payload"))
        using (var check = new StreamReader(Resource("digest"))) {
            string hash = Hash(payload);
            if (hash != check.ReadToEnd().Trim()) throw new InvalidDataException("Damaged setup file.");
            payload.Position = 0;
            string version = "app-" + hash.Substring(0, 16);
            string app = Path.Combine(Root, version);
            string stage = Path.Combine(Root, "install-" + Guid.NewGuid().ToString("N"));
            if (!verifyOnly) CheckRoot();
            bool existing = !verifyOnly && Directory.Exists(app);
            if (existing) CheckPath(app);
            var files = new HashSet<string>(StringComparer.OrdinalIgnoreCase);
            using (var archive = new ZipArchive(payload, ZipArchiveMode.Read, true)) {
                foreach (var entry in archive.Entries) {
                    if (!Regex.IsMatch(entry.FullName, @"\A(?:(?:runtime|engine)/)?[a-zA-Z0-9_][a-zA-Z0-9_ .-]*\z")
                        || !files.Add(entry.FullName)) throw new InvalidDataException("Invalid package path.");
                    using (var input = entry.Open()) {
                        if (verifyOnly) { input.CopyTo(Stream.Null); continue; }
                        string file = Path.Combine(existing ? app : stage, entry.FullName);
                        if (existing) {
                            CheckPath(Path.GetDirectoryName(file));
                            CheckPath(file);
                            using (var output = File.OpenRead(file))
                                if (Hash(output) != Hash(input)) throw new IOException("Modified program file: " + entry.Name);
                        } else {
                            Directory.CreateDirectory(Path.GetDirectoryName(file));
                            using (var output = new FileStream(file, FileMode.CreateNew, FileAccess.Write)) input.CopyTo(output);
                        }
                    }
                }
            }
            foreach (string required in new [] { Smart, Manager, "runtime/python.exe", "Desktop.ps1",
                      "Smart-Shortcuts.ps1", "Codex-Profile-Manager.ps1", "run_manager.py", "runtime/LICENSE.txt" })
                if (!files.Contains(required)) throw new InvalidDataException("Incomplete package.");
            if (verifyOnly) return;
            if (!existing) Directory.Move(stage, app);
            foreach (string exe in new [] { Manager, Smart }) {
                Publish(Path.Combine(Root, exe), stream => {
                    using (var source = File.OpenRead(Path.Combine(app, exe))) source.CopyTo(stream);
                });
            }
            byte[] data = Encoding.ASCII.GetBytes(version);
            Publish(Current, stream => stream.Write(data, 0, data.Length));
            Shortcuts(app);
        }
    }

    static void Install()
    {
        bool acquired;
        using (var mutex = new Mutex(true, @"Local\CodexProfileManager.Setup", out acquired)) {
            if (!acquired) throw new IOException("Setup is already running.");
            try { Deploy(false); }
            finally { mutex.ReleaseMutex(); }
        }
    }

    static Window CreateWindow()
    {
        Window w;
        using (var layout = Resource("layout")) w = (Window)XamlReader.Load(layout);
        var icon = new BitmapImage();
        using (var png = Resource("logo")) {
            icon.BeginInit();
            icon.CacheOption = BitmapCacheOption.OnLoad;
            icon.StreamSource = png;
            icon.EndInit();
        }
        w.Icon = icon;
        ((Image)w.FindName("Logo")).Source = icon;
        var panel = (StackPanel)w.FindName("Panel");
        var install = (Button)w.FindName("Install");
        var language = (Button)w.FindName("Language");
        var cancel = (Button)w.FindName("Cancel");
        var intro = (TextBlock)w.FindName("Intro");
        var smart = (TextBlock)w.FindName("Smart");
        var details = (TextBlock)w.FindName("Details");
        var info = (TextBlock)w.FindName("Info");
        string[] en = { intro.Text, smart.Text, details.Text, info.Text, (string)cancel.Content, (string)install.Content };
        bool fa = false;
        language.Click += delegate {
            fa = !fa;
            panel.FlowDirection = fa ? FlowDirection.RightToLeft : FlowDirection.LeftToRight;
            language.Content = fa ? "English" : "فارسی";
            intro.Text = fa ? "نصب برای کاربر فعلی ویندوز" : en[0];
            smart.Text = fa ? "به آخرین پنجره برگردید. اگر همهٔ پروفایل‌ها متوقف شده باشند، آخرین پروفایلی که متوقف شده باز می‌شود." : en[1];
            details.Text = fa ? "میان‌بر هوشمند و پنل مدیریت به دسکتاپ و منوی Start اضافه می‌شوند. ورود و چت‌های هر حساب جدا می‌مانند." : en[2];
            info.Text = fa ? "برنامهٔ رسمی Codex باید نصب باشد. پایتون همراه این بسته است. تنظیم توقف خودکار تغییر نمی‌کند." : en[3];
            cancel.Content = fa ? "انصراف" : en[4];
            install.Content = fa ? "نصب و اجرا" : en[5];
        };
        if (System.Globalization.CultureInfo.CurrentUICulture.TwoLetterISOLanguageName == "fa")
            language.RaiseEvent(new RoutedEventArgs(Button.ClickEvent));
        bool busy = false;
        w.Closing += (s, e) => { if (busy) e.Cancel = true; };
        install.Click += async delegate {
            busy = true;
            install.IsEnabled = language.IsEnabled = cancel.IsEnabled = false;
            install.Content = fa ? "در حال نصب…" : "Installing…";
            try {
                await Task.Run((Action)Install);
                Process.Start(new ProcessStartInfo(Path.Combine(Root, Manager)) { UseShellExecute = false });
                busy = false;
                w.Close();
            } catch (Exception ex) {
                MessageBox.Show(w, ex.Message, w.Title, MessageBoxButton.OK, MessageBoxImage.Error);
                busy = false;
                install.IsEnabled = language.IsEnabled = cancel.IsEnabled = true;
                install.Content = fa ? "نصب و اجرا" : en[5];
            }
        };
        return w;
    }

    [STAThread]
    static int Main(string[] args)
    {
        try {
            if (args.Length == 0) { CreateWindow().ShowDialog(); return 0; }
            if (args.Length != 1) return 2;
            if (args[0] == "--verify") { CreateWindow().Close(); Deploy(true); return 0; }
            if (args[0] != "--install") return 2;
            Install();
            return 0;
        } catch (Exception ex) {
            if (args.Length == 0) MessageBox.Show(ex.Message, "Codex Profile Manager");
            else Console.Error.WriteLine(ex.ToString());
            return 1;
        }
    }
}
