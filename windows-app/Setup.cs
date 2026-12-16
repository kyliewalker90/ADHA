using System;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Net;
using System.Diagnostics;
using System.Windows.Forms;
using Microsoft.Win32;
using System.Threading.Tasks;
using System.Reflection;
[assembly: AssemblyTitle("ADHA Pro Setup")]
[assembly: AssemblyVersion("1.4.4.0")]
class Setup : Form {
 const string rev = "33277cbfd6f75352e7f71d0a6ef0338c227ab0c8";
 const string title = "ADHA Pro 1.4";
 static string home = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","ADHA Pro");
 static string log = Path.Combine(home,"setup.log");
 static string shortcut = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),title+".lnk");
 static string reg = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\ADHAPro14";
 Label status = new Label();
 ProgressBar bar = new ProgressBar();
 Button start = new Button();
 bool busy;
 Setup(){
  Text=title+" | Windows Setup"; ClientSize=new Size(540,285); StartPosition=FormStartPosition.CenterScreen;
  BackColor=Color.White; Font=new Font("Segoe UI",10); MaximizeBox=false; FormBorderStyle=FormBorderStyle.FixedDialog;
  Controls.Add(new Label{Text=title,Location=new Point(26,22),AutoSize=true,Font=new Font("Segoe UI",21,FontStyle.Bold),ForeColor=Color.FromArgb(20,54,90)});
  status.SetBounds(30,83,480,93);
  status.Text="Install for this Windows account. Setup downloads the app and Google Android platform-tools, including Python 3.12 if needed. Internet required.\r\n\r\nExisting backups and drivers are left in place.";
  bar.SetBounds(30,185,480,6);
  start.SetBounds(347,215,163,42); start.Text="Install"; start.BackColor=Color.FromArgb(14,92,132);start.ForeColor=Color.White;start.FlatStyle=FlatStyle.Flat;
  Controls.AddRange(new Control[]{status,bar,start});
  FormClosing+=(s,e)=>{e.Cancel=busy;};
  start.Click+=async (s,e)=>{
   if(start.Text=="Close"){Close();return;}
   busy=true;start.Enabled=false;bar.Style=ProgressBarStyle.Marquee;
   try {await Task.Run((Action)Install);status.Text="Installation complete. Open ADHA Pro 1.4 from the Start menu.";bar.Value=100;}
   catch(Exception ex){status.Text="Setup stopped. "+ex.Message+"\r\nLog: "+log;try{File.AppendAllText(log,ex.ToString());}catch{}}
   finally{busy=false;start.Enabled=true;start.Text="Close";bar.Style=ProgressBarStyle.Blocks;}
  };
 }
 void Step(string text){Invoke(new Action(()=>status.Text=text)); File.AppendAllText(log,"\r\n"+text+"\r\n");}
 static string Q(string p){return "\""+p+"\"";}
 static void Run(string exe,string args,string dir){
  var psi=new ProcessStartInfo(exe,args){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=dir,RedirectStandardOutput=true,RedirectStandardError=true};
  psi.EnvironmentVariables.Remove("PYTHONPATH");psi.EnvironmentVariables.Remove("PYTHONHOME");
  File.AppendAllText(log,"\\r\\nStarting: "+exe+" "+args+" | cwd="+dir+"\\r\\n");
  if(!File.Exists(exe))throw new FileNotFoundException("Required executable was not found",exe);
  try {
  using(var p=Process.Start(psi)){
   var a=p.StandardOutput.ReadToEndAsync();var b=p.StandardError.ReadToEndAsync();
   p.WaitForExit(); File.AppendAllText(log,a.Result+b.Result);
   if(p.ExitCode!=0)throw new Exception(Path.GetFileName(exe)+" returned "+p.ExitCode+". See setup log.");
  }
  } catch(System.ComponentModel.Win32Exception ex) {
   File.AppendAllText(log,"Process launch failed: "+exe+" | NativeErrorCode="+ex.NativeErrorCode+" | "+ex+"\\r\\n");
   throw new IOException("Windows blocked launching "+Path.GetFileName(exe)+" (error "+ex.NativeErrorCode+"). Check the setup log for the full path and Windows security policy.",ex);
  }
 }
 static string Python(){
  foreach(var root in new[]{Registry.CurrentUser,Registry.LocalMachine}){
   using(var k=root.OpenSubKey(@"Software\Python\PythonCore\3.12\InstallPath")){
    if(k!=null){var path=Path.Combine((string)k.GetValue(""),"python.exe");if(File.Exists(path))return path;}
   }
  }return null;
 }
 static void Extract(string zip,string dir){
  string prefix="ADHA-"+rev+"/windows-app/";
  using(var z=ZipFile.OpenRead(zip)){
   foreach(var e in z.Entries){
    if(!e.FullName.StartsWith(prefix,StringComparison.Ordinal)||e.Name=="")continue;
    var rel=e.FullName.Substring(prefix.Length);
    if(!(rel.StartsWith("adha_pro/")||rel.StartsWith("packages/")||rel.StartsWith("tests/")||rel=="schema.sql"||rel=="setup_check.py"||rel=="requirements.txt"))continue;
    var path=Path.GetFullPath(Path.Combine(dir,rel));
    if(!path.StartsWith(dir+"\\",StringComparison.OrdinalIgnoreCase)||rel.Contains(":"))throw new InvalidDataException();
    Directory.CreateDirectory(Path.GetDirectoryName(path));e.ExtractToFile(path);
   }
  }
  if(!File.Exists(Path.Combine(dir,"setup_check.py")))throw new InvalidDataException("Incomplete app archive.");
 }
 void Install(){
  Directory.CreateDirectory(home);
  var dir=Path.Combine(home,"build-"+Guid.NewGuid().ToString("N").Substring(0,10));Directory.CreateDirectory(dir);
  ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
  using(var web=new WebClient()){
   web.Headers["User-Agent"]="ADHA-Pro-Setup";
   var py=Python();
   if(py==null){
    Step("Downloading Python 3.12.10 from python.org...");
    var runtime=Path.Combine(dir,"python-3.12.10-amd64.exe");
    web.DownloadFile("https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe",runtime);
    Step("Checking the Python Software Foundation signature...");
    Run(Path.Combine(Environment.SystemDirectory,@"WindowsPowerShell\v1.0\powershell.exe"),"-NoProfile -NonInteractive -Command "+Q("$s=Get-AuthenticodeSignature -LiteralPath '.\\python-3.12.10-amd64.exe'; if ($s.Status -ne 'Valid' -or $s.SignerCertificate.Subject -notmatch 'Python Software Foundation') { exit 1 }"),dir);
    Step("Installing Python for your account...");
    Run(runtime,"/passive InstallAllUsers=0 Include_launcher=0 Include_test=0 Include_tcltk=1 Include_pip=1 PrependPath=0 AssociateFiles=0",dir);
    File.Delete(runtime);py=Python();
    if(py==null)throw new Exception("Python 3.12 registration missing.");
   }
   Step("Downloading ADHA Pro and driver packages from GitHub...");
   var zip=Path.Combine(dir,"app.zip");
   web.DownloadFile("https://codeload.github.com/kyliewalker90/ADHA/zip/"+rev,zip);
   Step("Extracting application files...");Extract(zip,dir);File.Delete(zip);
   Step("Downloading Android platform-tools from Google...");
   web.DownloadFile("https://dl.google.com/android/repository/platform-tools-latest-windows.zip",zip);
   ZipFile.ExtractToDirectory(zip,dir);File.Delete(zip);
   foreach(string tool in new[]{"adb.exe","fastboot.exe"}){
    var path=Path.Combine(dir,"platform-tools",tool);
    Run(path,tool=="adb.exe"?"version":"--version",dir);
   }
   Step("Preparing a private Python environment...");
   if(!File.Exists(py))throw new FileNotFoundException("Python interpreter missing",py);
   Step("Python executable: "+py);
   // Python -I ignores Python's venv setup conventions on some installed
   // distributions; use the standard venv invocation and isolate via environment.
   Run(py,"-m venv env",dir);
   var envPython=Path.Combine(dir,@"env\Scripts\python.exe");
   if(!File.Exists(envPython))throw new FileNotFoundException("Virtual environment could not be created",envPython);
   var python=envPython;
   Step("Installing Windows USB, interface and encryption libraries...");
   Run(python,"-I -m pip --isolated install --disable-pip-version-check --prefer-binary -r requirements.txt",dir);
   Step("Testing startup, transfers, encrypted backups and support exports...");
   Run(python,"-X utf8 setup_check.py",dir);
   Step("Creating the Start menu shortcut...");
   var setup=Path.Combine(dir,"Setup.exe");File.Copy(Application.ExecutablePath,setup);
   dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
   dynamic link=shell.CreateShortcut(shortcut);
   link.TargetPath=Path.Combine(dir,@"env\Scripts\pythonw.exe");link.Arguments="-X utf8 -m adha_pro";link.WorkingDirectory=dir;link.Save();
   using(var k=Registry.CurrentUser.CreateSubKey(reg)){
    k.SetValue("DisplayName",title);k.SetValue("DisplayVersion","1.4.4");k.SetValue("InstallLocation",dir);k.SetValue("UninstallString",Q(setup)+" /uninstall");
   }
  }
 }
 static void Uninstall(){
  string dir=Path.GetDirectoryName(Application.ExecutablePath);
  if(!String.Equals((string)Registry.GetValue(@"HKEY_CURRENT_USER\"+reg,"InstallLocation",""),dir,StringComparison.OrdinalIgnoreCase)||!String.Equals(Path.GetDirectoryName(dir),home,StringComparison.OrdinalIgnoreCase)||!Path.GetFileName(dir).StartsWith("build-"))return;
  if(MessageBox.Show("Remove ADHA Pro? Backups, logs, Python and drivers will remain.",title,MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
  foreach(string name in new[]{"platform-tools","env","adha_pro","packages","tests","__pycache__"}){
   string p=Path.Combine(dir,name);if(Directory.Exists(p))Directory.Delete(p,true);
  }
  foreach(string name in new[]{"schema.sql","requirements.txt","setup_check.py"})File.Delete(Path.Combine(dir,name));
  File.Delete(shortcut);Registry.CurrentUser.DeleteSubKeyTree(reg,false);
  MessageBox.Show("ADHA Pro removed. The setup executable remains in "+dir,title);
 }
 [STAThread] static int Main(string[] args){
  if(args.Length==2 && args[0]=="/test"){
   string dir=Path.GetFullPath(args[1]);Directory.CreateDirectory(dir);
   var zip=Path.Combine(dir,"fixture.zip");
   using(var z=ZipFile.Open(zip,ZipArchiveMode.Create)){
    foreach(var name in new[]{"windows-app/setup_check.py","windows-app/adha_pro/main.py","windows-app/linux/test","public/other"})z.CreateEntry("ADHA-"+rev+"/"+name);
   }
   Extract(zip,dir);
   return File.Exists(Path.Combine(dir,@"adha_pro\main.py"))&&!Directory.Exists(Path.Combine(dir,"linux"))?0:1;
  }
  Application.EnableVisualStyles();
  try{if(args.Length==1&&args[0]=="/uninstall")Uninstall();else Application.Run(new Setup());return 0;}
  catch(Exception ex){MessageBox.Show(ex.Message,title);return 1;}
 }
}