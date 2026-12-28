// Windowless launchers with fixed, argument-free targets. Requires .NET Framework 4.7.2+.
using System;
using System.Diagnostics;
using System.IO;
using System.Text.RegularExpressions;
using System.Windows.Forms;

internal static class Launcher
{
    [STAThread]
    static int Main()
    {
        try
        {
            string root = AppDomain.CurrentDomain.BaseDirectory;
            string version = File.ReadAllText(Path.Combine(root, "current.txt")).Trim();
            if (!Regex.IsMatch(version, @"\Aapp-[a-f0-9]{16}\z"))
                throw new InvalidDataException("Reinstall Codex Profile Manager to repair the application files.");
            string app = Path.Combine(root, version);
#if SMART
            const string script = "Codex-Profile-Manager.ps1";
            const string arguments = " -Smart";
#else
            const string script = "Desktop.ps1";
            const string arguments = "";
#endif
            string target = Path.Combine(app, script);
            if (!File.Exists(target) || !File.Exists(Path.Combine(app, @"runtime\python.exe")) ||
                (File.GetAttributes(app) & FileAttributes.ReparsePoint) != 0)
                throw new IOException("Missing application files. Run Setup again.");
            using (Process child = Process.Start(new ProcessStartInfo {
                FileName = Path.Combine(Environment.SystemDirectory, @"WindowsPowerShell\v1.0\powershell.exe"),
                Arguments = "-NoLogo -NoProfile -STA -WindowStyle Hidden -ExecutionPolicy RemoteSigned -File \"" + target + "\"" + arguments,
                UseShellExecute = false, CreateNoWindow = true, WorkingDirectory = app
            })) { }
            return 0;
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "Codex Profile Manager", MessageBoxButtons.OK, MessageBoxIcon.Error);
            return 1;
        }
    }
}
