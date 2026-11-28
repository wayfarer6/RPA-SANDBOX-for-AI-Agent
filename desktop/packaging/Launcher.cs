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
            string prefix = executable == "pyw.exe" ? "-3 " : "";
            try
            {
                var info = new ProcessStartInfo(executable, prefix + "\"" + script + "\"");
                info.UseShellExecute = false;
                info.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
                using (var child = Process.Start(info)) { child.WaitForExit(); return child.ExitCode; }
            }
            catch (System.ComponentModel.Win32Exception) { }
        }
        MessageBox.Show("Install 64-bit Python 3.11 with Tkinter from python.org, then reopen RPA Sandbox.", "RPA Sandbox");
        return 1;
    }
}
