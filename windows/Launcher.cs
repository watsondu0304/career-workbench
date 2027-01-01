using System;
using System.Diagnostics;
using System.IO;
using System.IO.Compression;
using System.Reflection;
using System.Threading;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Career Workbench")]
[assembly: AssemblyDescription("求职工作台 · 本地筛选与投递助手")]
[assembly: AssemblyProduct("Career Workbench")]
[assembly: AssemblyVersion("1.2.0.0")]
[assembly: AssemblyFileVersion("1.2.0.0")]

internal static class Launcher {
    static string Python() {
        string custom = Environment.GetEnvironmentVariable("CW_PYTHON");
        if (!String.IsNullOrWhiteSpace(custom)) {
            if (!Path.IsPathRooted(custom) || !File.Exists(custom) ||
                    !String.Equals(Path.GetFileName(custom), "python.exe", StringComparison.OrdinalIgnoreCase))
                throw new IOException("CW_PYTHON 应指向本机 python.exe。");
            return custom;
        }
        foreach (RegistryKey hive in new [] {Registry.CurrentUser, Registry.LocalMachine}) {
            for (int minor=16; minor>=8; minor--) {
                using (var key=hive.OpenSubKey(@"SOFTWARE\Python\PythonCore\3."+minor+@"\InstallPath")) {
                    if (key==null) continue;
                    string exe=Path.Combine(Convert.ToString(key.GetValue("")),"python.exe");
                    if (Path.IsPathRooted(exe) && File.Exists(exe)) return exe;
                }
            }
        }
        string home=Environment.GetFolderPath(Environment.SpecialFolder.UserProfile);
        foreach (string dir in new [] {"miniconda3","anaconda3"}) {
            string python=Path.Combine(home,dir,"python.exe");
            if (File.Exists(python)) return python;
        }
        foreach (string dir in Environment.GetEnvironmentVariable("PATH").Split(';')) {
            if (!Path.IsPathRooted(dir) || dir.IndexOf("WindowsApps",StringComparison.OrdinalIgnoreCase)>=0) continue;
            string python=Path.Combine(dir,"python.exe");
            if (File.Exists(python)) return python;
        }
        throw new IOException("请安装 Python 3.8 或更新版本，或用 CW_PYTHON 指定 python.exe。");
    }

    static int Run(bool check, string folder) {
        string root=Path.Combine(Path.GetTempPath(),"CareerWorkbench-"+Guid.NewGuid().ToString("N"));
        Directory.CreateDirectory(root);
        try {
            using (var source=Assembly.GetExecutingAssembly().GetManifestResourceStream("Skill"))
            using (var zip=new ZipArchive(source, ZipArchiveMode.Read)) {
                foreach (var e in zip.Entries) {
                    string file=Path.GetFullPath(Path.Combine(root,e.FullName));
                    if (!file.StartsWith(root+Path.DirectorySeparatorChar,StringComparison.OrdinalIgnoreCase)
                          || !e.FullName.StartsWith("career-workbench/")) throw new InvalidDataException();
                    Directory.CreateDirectory(Path.GetDirectoryName(file));
                    e.ExtractToFile(file);
                }
            }
            string script=Path.Combine(root,@"career-workbench\scripts\job_board.py");
            var p=new ProcessStartInfo();
            p.FileName=Python();
            p.WorkingDirectory=root;
            p.UseShellExecute=false;
            p.CreateNoWindow=true;
            p.Arguments="-I -B -X utf8 \""+script+"\" "+(check ? "--self-test" : "--desktop");
            if (folder!=null) p.Arguments+=" --data-dir \""+folder+"\\.\"";
            using (var child=Process.Start(p)) {
                child.WaitForExit();
                if (child.ExitCode!=0) throw new IOException("启动失败。请确认 Python 版本、数据目录权限和本机浏览器。");
            }
            return 0;
        } finally {
            if (Directory.Exists(root)) Directory.Delete(root,true);
        }
    }

    [STAThread] static int Main(string[] args) {
        bool check=args.Length==1 && args[0]=="--self-test";
        bool custom=args.Length==2 && args[0]=="--data-dir" && !String.IsNullOrWhiteSpace(args[1]);
        if (args.Length!=0 && !check && !custom) return 2;
        try {
            bool owned;
            using (var mutex=new Mutex(true,check?null:@"Local\CareerWorkbenchPortableBoard",out owned)) {
                if (!owned) throw new IOException("工作台正在运行，请在原浏览器页使用「退出工作台」。");
                return Run(check,custom ? Path.GetFullPath(args[1]) : null);
            }
        } catch (Exception e) {
            if (!check) MessageBox.Show(e.Message,"Career Workbench",MessageBoxButtons.OK,MessageBoxIcon.Information);
            return 1;
        }
    }
}
