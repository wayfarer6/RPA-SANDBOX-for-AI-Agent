using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Launcher
{
    [STAThread]
    private static int Main()
    {
        string script = Path.Combine(AppDomain.CurrentDomain.BaseDirectory, "resources", "welcome.py");
        string custom = Environment.GetEnvironmentVariable("RPA_DESKTOP_PYTHON");
        foreach (string executable in new[] { custom, "pyw.exe", "pythonw.exe" })
        {
            if (String.IsNullOrEmpty(executable)) continue;
            string prefix = executable == "pyw.exe" ? "-3.13 " : "";
            try
            {
                var probe = new ProcessStartInfo(executable, prefix + "-c \"import sys, struct, tkinter; sys.exit(0 if sys.version_info[:2] == (3, 13) and struct.calcsize('P') == 8 else 1)\"");
                probe.UseShellExecute = false;
                probe.CreateNoWindow = true;
                using (var check = Process.Start(probe)) { check.WaitForExit(); if (check.ExitCode != 0) continue; }
                var info = new ProcessStartInfo(executable, prefix + "\"" + script + "\"");
                info.UseShellExecute = false;
                info.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
                using (var child = Process.Start(info)) { child.WaitForExit(); return child.ExitCode; }
            }
            catch (System.ComponentModel.Win32Exception) { }
        }
        const string download = "https://www.python.org/ftp/python/3.13.16/python-3.13.16-amd64.exe";
        if (MessageBox.Show("Install Python 3.13 (64-bit) with pip and Tcl/Tk, then reopen RPA Sandbox.\n\n" + download + "\n\nOpen the installer download?", "RPA Sandbox", MessageBoxButtons.YesNo) == DialogResult.Yes)
            Process.Start(new ProcessStartInfo(download) { UseShellExecute = true });
        return 1;
    }
}
