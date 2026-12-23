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
[assembly: AssemblyVersion("1.9.0.0")]
class Setup : Form {
 const string title = "ADHA Pro 1.9";
 // Keep the 1.6 shortcut path and registry key so activation rollback also covers upgrades.
 const string shortcutName = "ADHA Pro 1.6.lnk";
 static string home = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),"Programs","ADHA Pro");
 static string log = Path.Combine(home,"setup.log");
 static string shortcut = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Programs),shortcutName);
 static string reg = @"Software\Microsoft\Windows\CurrentVersion\Uninstall\ADHAPro16";
 Label status = new Label();
 ProgressBar bar = new ProgressBar();
 Button start = new Button();
 bool busy;
 Setup(){
  Text=title+" | Windows Setup"; ClientSize=new Size(540,285); StartPosition=FormStartPosition.CenterScreen;
  BackColor=Color.White; Font=new Font("Segoe UI",10); MaximizeBox=false; FormBorderStyle=FormBorderStyle.FixedDialog;
  Controls.Add(new Label{Text=title,Location=new Point(26,22),AutoSize=true,Font=new Font("Segoe UI",21,FontStyle.Bold),ForeColor=Color.FromArgb(20,54,90)});
  status.SetBounds(30,83,480,93);
  status.Text="Install for this Windows account. Python is included. An internet connection is needed for Android platform-tools from Google.\r\n\r\nExisting backups and drivers are left in place.";
  bar.SetBounds(30,185,480,6);
  start.SetBounds(347,215,163,42); start.Text="Install"; start.BackColor=Color.FromArgb(14,92,132);start.ForeColor=Color.White;start.FlatStyle=FlatStyle.Flat;
  Controls.AddRange(new Control[]{status,bar,start});
  FormClosing+=(s,e)=>{e.Cancel=busy;};
  start.Click+=async (s,e)=>{
   if(start.Text=="Close"){Close();return;}
   busy=true;start.Enabled=false;bar.Style=ProgressBarStyle.Marquee;
   try {await Task.Run((Action)Install);status.Text="Installation complete. Open ADHA Pro 1.6 from the Start menu.";bar.Value=100;}
   catch(Exception ex){status.Text="Setup stopped. "+ex.Message+"\r\nLog: "+log;try{AppendLog(ex.ToString());}catch{}}
   finally{busy=false;start.Enabled=true;start.Text="Close";bar.Style=ProgressBarStyle.Blocks;}
  };
 }
 static void AppendLog(string text){
  // A log viewer or a copy operation can briefly deny write sharing.
  for(int attempt=0;;attempt++){
   try{File.AppendAllText(log,text);return;}
   catch(IOException ex){
    int code=ex.HResult & 0xffff;
    if(code!=32 && code!=33)throw;
    if(attempt==3){
     // Keep diagnostics without blocking installation on a long-lived reader.
     File.AppendAllText(log+".pending",text);
     return;
    }
    System.Threading.Thread.Sleep(50 << attempt);
   }
  }
 }
 void Step(string text){Invoke(new Action(()=>status.Text=text)); AppendLog("\r\n"+text+"\r\n");}
 static string Q(string p){return "\""+p+"\"";}
 static void Run(string exe,string args,string dir){
  var psi=new ProcessStartInfo(exe,args){UseShellExecute=false,CreateNoWindow=true,WorkingDirectory=dir,RedirectStandardOutput=true,RedirectStandardError=true};
  psi.EnvironmentVariables.Remove("PYTHONPATH");psi.EnvironmentVariables.Remove("PYTHONHOME");
  AppendLog("\r\nStarting: "+exe+" "+args+" | cwd="+dir+"\r\n");
  if(!File.Exists(exe))throw new FileNotFoundException("Required executable was not found",exe);
  try {
  using(var p=Process.Start(psi)){
   var a=p.StandardOutput.ReadToEndAsync();var b=p.StandardError.ReadToEndAsync();
   p.WaitForExit(); AppendLog(a.Result+b.Result);
   if(p.ExitCode!=0)throw new Exception(Path.GetFileName(exe)+" returned "+p.ExitCode+". See setup log.");
  }
  } catch(System.ComponentModel.Win32Exception ex) {
   AppendLog("Process launch failed: "+exe+" | NativeErrorCode="+ex.NativeErrorCode+" | "+ex+"\r\n");
   throw new IOException("Windows blocked launching "+Path.GetFileName(exe)+" (error "+ex.NativeErrorCode+"). Check the setup log for the full path and Windows security policy.",ex);
  }
 }
 static void Extract(string dir){
  using(var payload=Assembly.GetExecutingAssembly().GetManifestResourceStream("payload.zip"))
  using(var archive=new ZipArchive(payload,ZipArchiveMode.Read)){
   archive.ExtractToDirectory(dir);
  }
  foreach(string file in new[]{@"runtime\python.exe",@"runtime\pythonw.exe",@"adha_pro\main.py","setup_check.py","schema.sql"}){
   if(!File.Exists(Path.Combine(dir,file)))throw new InvalidDataException("Missing installer file: "+file);
  }
 }
 static void DownloadTools(string dir){
  string zip=Path.Combine(dir,"tools.zip");
  using(var web=new WebClient()){
   web.Headers["User-Agent"]="ADHA-Pro-Setup";
   for(int attempt=1;;attempt++){
    try{
     web.DownloadFile("https://dl.google.com/android/repository/platform-tools-latest-windows.zip",zip);
     break;
    }catch(WebException e){
     if(attempt==3 || (e.Status!=WebExceptionStatus.NameResolutionFailure &&
       e.Status!=WebExceptionStatus.Timeout && e.Status!=WebExceptionStatus.ConnectFailure))throw;
     AppendLog("Retrying platform tools download: "+e.Status+"\r\n");
     System.Threading.Thread.Sleep(2000*attempt);
    }
   }
  }
  ZipFile.ExtractToDirectory(zip,dir);
  File.Delete(zip);
  foreach(string tool in new[]{"adb.exe","fastboot.exe"}){
   Run(Path.Combine(dir,"platform-tools",tool),tool=="adb.exe"?"version":"--version",dir);
  }
 }
 static void Activate(string dir,string key,string linkPath,Action verify){
  string setup=Path.Combine(dir,"Setup.exe");
  string temp=Path.Combine(Path.GetDirectoryName(linkPath),Guid.NewGuid().ToString("N")+".lnk");
  string backup=temp+".old";
  bool changed=false, existed=false;
  var old=new System.Collections.Generic.Dictionary<string,string>();
  string[] names={"DisplayName","DisplayVersion","InstallLocation","UninstallString"};
  using(var previous=Registry.CurrentUser.OpenSubKey(key)){
   existed=previous!=null;
   if(existed)foreach(string n in names)old[n]=(string)previous.GetValue(n,null,RegistryValueOptions.DoNotExpandEnvironmentNames);
  }
  try{
   dynamic shell=Activator.CreateInstance(Type.GetTypeFromProgID("WScript.Shell"));
   dynamic link=shell.CreateShortcut(temp);
   link.TargetPath=Path.Combine(dir,@"runtime\pythonw.exe");
   link.Arguments="-E -s -X utf8 -m adha_pro";link.WorkingDirectory=dir;link.Save();
   if(File.Exists(linkPath))File.Replace(temp,linkPath,backup);
   else File.Move(temp,linkPath);
   changed=true;
   using(var k=Registry.CurrentUser.CreateSubKey(key)){
    k.SetValue("DisplayName",title);     k.SetValue("DisplayVersion","1.9.0");
    k.SetValue("UninstallString",Q(setup)+" /uninstall");
    k.SetValue("InstallLocation",dir);
   }
   verify();
  }catch{
   if(changed){
    if(File.Exists(backup))File.Replace(backup,linkPath,null);
    else File.Delete(linkPath);
    if(existed){
     using(var k=Registry.CurrentUser.CreateSubKey(key)){
      foreach(var pair in old){
       if(pair.Value==null)k.DeleteValue(pair.Key,false);
       else k.SetValue(pair.Key,pair.Value);
      }
     }
    }else Registry.CurrentUser.DeleteSubKeyTree(key,false);
   }
   throw;
  }finally{
   try{File.Delete(temp);}catch(IOException){}
  }
  try{File.Delete(backup);}catch(IOException){}
 }
 void Install(){
  Directory.CreateDirectory(home);
  string dir=Path.Combine(home,"build-"+Guid.NewGuid().ToString("N").Substring(0,12));
  Directory.CreateDirectory(dir);
  try{
   Step("Extracting ADHA Pro and its private Python runtime...");
   Extract(dir);
   ServicePointManager.SecurityProtocol=SecurityProtocolType.Tls12;
   Step("Downloading Android platform-tools from Google...");
   DownloadTools(dir);
   Step("Testing startup, transfers, encrypted backups and support exports...");
   Run(Path.Combine(dir,@"runtime\python.exe"),"-E -s -X utf8 setup_check.py",dir);
   File.Copy(Application.ExecutablePath,Path.Combine(dir,"Setup.exe"));
   Step("Creating the Start menu shortcut...");
   Activate(dir,reg,shortcut,delegate{
    if(!File.Exists(shortcut) || (string)Registry.GetValue(@"HKEY_CURRENT_USER\"+reg,"InstallLocation","")!=dir)
     throw new IOException("Failed to register the new installation.");
   });
  }catch{
   try{Directory.Delete(dir,true);}catch(Exception e){AppendLog("Cleanup failed: "+e.Message+"\r\n");}
   throw;
  }
 }
 static int SelfTest(string dir){
  if(Directory.Exists(dir))return 2;
  Directory.CreateDirectory(dir);
  string key=@"Software\ADHA-Test-"+Guid.NewGuid().ToString("N");
  string link=Path.Combine(dir,"test.lnk");
  try{
   Extract(dir);
   log=Path.Combine(dir,"test.log");
   Run(Path.Combine(dir,@"runtime\python.exe"),"-E -s -X utf8 -m adha_pro --version",dir);
   if(!File.ReadAllText(log).Contains("ADHA Pro 1.9.0"))return 3;
   using(var reader=File.Open(log,FileMode.Open,FileAccess.Read,FileShare.Read)){
    Run(Path.Combine(dir,@"runtime\python.exe"),"-E -s -X utf8 -m adha_pro --version",dir);
    if(!File.ReadAllText(log+".pending").Contains("ADHA Pro 1.9.0"))return 7;
   }
   AppendLog("logging resumed");
   if(!File.ReadAllText(log).EndsWith("logging resumed"))return 8;
   File.WriteAllText(link,"previous");
   using(var k=Registry.CurrentUser.CreateSubKey(key))k.SetValue("InstallLocation","previous");
   try{Activate(dir,key,link,delegate{throw new InvalidOperationException("rollback test");});return 4;}
   catch(InvalidOperationException e){if(e.Message!="rollback test")throw;}
   if(File.ReadAllText(link)!="previous" || (string)Registry.GetValue(@"HKEY_CURRENT_USER\"+key,"InstallLocation","")!="previous")return 5;
   return 0;
  }finally{Registry.CurrentUser.DeleteSubKeyTree(key,false);}
 }
 static void Uninstall(){
  string dir=Path.GetDirectoryName(Application.ExecutablePath);
  if(!String.Equals((string)Registry.GetValue(@"HKEY_CURRENT_USER\"+reg,"InstallLocation",""),dir,StringComparison.OrdinalIgnoreCase)||!String.Equals(Path.GetDirectoryName(dir),home,StringComparison.OrdinalIgnoreCase)||!Path.GetFileName(dir).StartsWith("build-"))return;
  if(MessageBox.Show("Remove ADHA Pro? Backups, logs, Python and drivers will remain.",title,MessageBoxButtons.YesNo)!=DialogResult.Yes)return;
  foreach(string name in new[]{"platform-tools","runtime","adha_pro","packages","tests","__pycache__"}){
   string p=Path.Combine(dir,name);if(Directory.Exists(p))Directory.Delete(p,true);
  }
  foreach(string name in new[]{"schema.sql","requirements.txt","windows-runtime.lock","setup_check.py"})File.Delete(Path.Combine(dir,name));
  File.Delete(shortcut);Registry.CurrentUser.DeleteSubKeyTree(reg,false);
  MessageBox.Show("ADHA Pro removed. The setup executable remains in "+dir,title);
 }
 [STAThread] static int Main(string[] args){
  if(args.Length==2 && args[0]=="/test"){
   try{return SelfTest(Path.GetFullPath(args[1]));}
   catch(Exception e){Console.Error.WriteLine(e);return 1;}
  }
  bool created;
  using(var gate=new System.Threading.Mutex(true,@"Local\ADHAProSetup16",out created)){
   if(!created)return 6;
   Application.EnableVisualStyles();
   try{if(args.Length==1&&args[0]=="/uninstall")Uninstall();else Application.Run(new Setup());return 0;}
   catch(Exception ex){MessageBox.Show(ex.Message,title);return 1;}
  }
 }
}
