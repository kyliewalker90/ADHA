<#
.SYNOPSIS
Exercises the real ADHA Pro Windows installer and Start-menu launch.

.DESCRIPTION
Run in an interactive Windows 10/11 x64 VM with network access, as a
standard user, from a clean snapshot without ADHA. Use x64 Windows
PowerShell (-STA). Build the installer separately and copy it to the VM;
the test VM must not have Python 3.12 for NoPython. To build, run
windows-app\build-setup.ps1 on a separate Windows machine, then copy
windows-app\outputs\ADHAPro-Setup.exe. Revert the snapshot
afterwards. The script does not change execution policy or remove software.

Run NoPython first. To check isolation from an existing interpreter, restore the clean
snapshot, install the official x64 Python 3.12 for this user, then rerun
with ExistingPython. For Upgrade, start with a disposable 1.6.0 installation. The initial app welcome dialog may be dismissed
with No. If setup fails, inspect setup.log locally before sharing it.

.EXAMPLE
.\test-clean-install.ps1 -Installer C:\staging\ADHAPro-Setup.exe

.EXAMPLE
.\test-clean-install.ps1 -Installer C:\staging\ADHAPro-Setup.exe -Scenario ExistingPython
#>
[CmdletBinding()]
param(
    [Parameter(Mandatory)] [string] $Installer,
    [ValidateSet('NoPython', 'ExistingPython', 'Upgrade')] [string] $Scenario = 'NoPython',
    # A fresh Windows guest can spend over 15 minutes verifying and installing Python.
    [ValidateRange(30, 1800)] [int] $InstallTimeoutSeconds = 1800
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

if (-not [Environment]::Is64BitProcess -or -not [Environment]::UserInteractive -or
    [Threading.Thread]::CurrentThread.GetApartmentState() -ne 'STA') {
    throw 'Run in an interactive x64 Windows PowerShell session in STA mode.'
}
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
if ($identity.Groups | Where-Object { $_.Value -eq 'S-1-5-32-544' }) {
    throw 'Use a standard Windows account, not an administrator account.'
}
$appHome = Join-Path ([Environment]::GetFolderPath('LocalApplicationData')) 'Programs\ADHA Pro'
$log = Join-Path $appHome 'setup.log'
$uninstall = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall\ADHAPro16'
$linkPath = Join-Path ([Environment]::GetFolderPath('Programs')) 'ADHA Pro 1.6.lnk'
$previous = $null
$logOffset = 0
if ($Scenario -eq 'Upgrade') {
    $old = Get-ItemProperty -LiteralPath $uninstall
    if ($old.DisplayVersion -ne '1.6.0' -or !(Test-Path -LiteralPath $linkPath)) {
        throw 'Upgrade requires an installed copy of ADHA Pro 1.6.0.'
    }
    $previous = $old.InstallLocation
    $logOffset = (Get-Content -LiteralPath $log -Raw).Length
} else {
    foreach ($path in @($appHome, $uninstall, $linkPath)) {
        if (Test-Path -LiteralPath $path) { throw "Not a clean ADHA snapshot: $path exists." }
    }
}

$pythonKeys = @(
    'HKCU:\Software\Python\PythonCore\3.12\InstallPath',
    'HKLM:\Software\Python\PythonCore\3.12\InstallPath'
)
$before = foreach ($key in $pythonKeys) {
    if (Test-Path -LiteralPath $key) { (Get-Item -LiteralPath $key).GetValue('') }
}
$registeredPython = $null
foreach ($key in $pythonKeys) {
    if (-not (Test-Path -LiteralPath $key)) { continue }
    $root = (Get-Item -LiteralPath $key).GetValue('')
    if (-not $root) { continue }
    $candidate = Join-Path $root 'python.exe'
    if (Test-Path -LiteralPath $candidate -PathType Leaf) {
        $registeredPython = $candidate
        break
    }
}
if ($Scenario -eq 'NoPython' -and $registeredPython) {
    throw 'NoPython requires a VM without a registered x64 Python 3.12.'
}
if ($Scenario -eq 'ExistingPython' -and -not $registeredPython) {
    throw 'ExistingPython requires the official registered x64 Python 3.12.'
}

function Wait-ForResult([string] $Description, [int] $Seconds, [scriptblock] $Probe) {
    $timer = [Diagnostics.Stopwatch]::StartNew()
    while ($timer.Elapsed.TotalSeconds -lt $Seconds) {
        $result = & $Probe
        if ($result) { return $result }
        Start-Sleep -Milliseconds 500
    }
    throw "Timed out waiting for $Description."
}

Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$installerPath = (Resolve-Path -LiteralPath $Installer).ProviderPath
$setup = Start-Process -FilePath $installerPath -PassThru
try {
    $installButton = Wait-ForResult 'the Setup Install button' 45 {
        $setup.Refresh()
        if ($setup.HasExited) { throw "Setup exited before showing Install (code $($setup.ExitCode))." }
        if ($setup.MainWindowHandle -eq [IntPtr]::Zero) { return }
        $window = [Windows.Automation.AutomationElement]::FromHandle($setup.MainWindowHandle)
        $name = [Windows.Automation.PropertyCondition]::new(
            [Windows.Automation.AutomationElement]::NameProperty, 'Install')
        $button = $window.FindFirst([Windows.Automation.TreeScope]::Descendants, $name)
        if ($button -and $button.Current.IsEnabled) { $button }
    }
    $invoke = $null
    if ($installButton.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern, [ref]$invoke)) {
        $invoke.Invoke()
    } else {
        # Some WinForms providers expose the button without InvokePattern.
        # Send BM_CLICK only to the Install child of this Setup window.
        Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class SetupButton {
    [DllImport("user32.dll", CharSet = CharSet.Unicode)]
    public static extern IntPtr FindWindowEx(IntPtr parent, IntPtr after, IntPtr cls, string title);
    [DllImport("user32.dll")]
    public static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr wp, IntPtr lp);
}
'@
        $zero = [IntPtr]::Zero
        $handle = [SetupButton]::FindWindowEx($setup.MainWindowHandle, $zero, $zero, 'Install')
        if ($handle -eq $zero -or -not [SetupButton]::PostMessage($handle, 0x00F5, $zero, $zero)) {
            throw 'Could not activate the Setup Install button.'
        }
    }

    $null = Wait-ForResult 'successful installation' $InstallTimeoutSeconds {
        $setup.Refresh()
        if ($setup.HasExited) { throw "Setup exited before writing the installation record (code $($setup.ExitCode))." }
        if ($setup.MainWindowHandle -eq [IntPtr]::Zero) { return }
        $window = [Windows.Automation.AutomationElement]::FromHandle($setup.MainWindowHandle)
        $labels = [Windows.Automation.PropertyCondition]::new(
            [Windows.Automation.AutomationElement]::ControlTypeProperty, [Windows.Automation.ControlType]::Text)
        foreach ($label in $window.FindAll([Windows.Automation.TreeScope]::Descendants, $labels)) {
            if ($label.Current.Name -like 'Setup stopped.*') { throw $label.Current.Name }
        }
        if ((Test-Path -LiteralPath $uninstall) -and (Test-Path -LiteralPath $linkPath)) {
            $current = Get-ItemProperty -LiteralPath $uninstall
            if ($current.InstallLocation -and $current.InstallLocation -ine $previous) { $true }
        }
    }
    # Setup sets its closing guard back to false after completing installation.
    $null = Wait-ForResult 'Setup to close' 15 {
        $setup.Refresh()
        if ($setup.HasExited) { return $true }
        [void] $setup.CloseMainWindow()
    }

    $entry = Get-ItemProperty -LiteralPath $uninstall
    $dir = [IO.Path]::GetFullPath($entry.InstallLocation)
    if ((Split-Path -Parent $dir) -ine $appHome -or (Split-Path -Leaf $dir) -notlike 'build-*') {
        throw "Unexpected installation location: $dir"
    }
    foreach ($relative in @('Setup.exe', 'runtime\python.exe', 'runtime\pythonw.exe',
                            'adha_pro\main.py', 'platform-tools\adb.exe', 'platform-tools\fastboot.exe')) {
        if (-not (Test-Path -LiteralPath (Join-Path $dir $relative) -PathType Leaf)) {
            throw "Installation is missing $relative."
        }
    }
    $setupLog = (Get-Content -LiteralPath $log -Raw).Substring($logOffset)
    if ($setupLog -notmatch 'Extracting ADHA Pro and its private Python runtime' -or
        $setupLog -notmatch 'Creating the Start menu shortcut' -or
        $setupLog -match 'Process launch failed:') {
        throw 'The setup log is missing expected milestones or shows a process-launch failure.'
    }
    if ($entry.DisplayVersion -ne '1.6.5') { throw 'Unexpected installed version.' }
    $runtime = Join-Path $dir 'runtime\python.exe'
    if (-not $setupLog.Contains("Starting: $runtime -E -s -X utf8 setup_check.py") -or
        $setupLog -match 'Win32 exception occurred releasing IUnknown|Downloading Python|Installing Python for your account') {
        throw 'Setup did not use the private runtime cleanly.'
    }
    $version = & $runtime -E -s -X utf8 -c "import sys; sys.path.insert(0, sys.argv[1]); import adha_pro; print(adha_pro.__version__)" $dir
    if ($LASTEXITCODE -ne 0 -or $version -ne '1.6.5') { throw 'App version mismatch.' }
    $after = foreach ($key in $pythonKeys) {
        if (Test-Path -LiteralPath $key) { (Get-Item -LiteralPath $key).GetValue('') }
    }
    if (($before -join '|') -cne ($after -join '|')) { throw 'Setup changed system Python registration.' }
    $shortcut = (New-Object -ComObject WScript.Shell).CreateShortcut($linkPath)
    if ($shortcut.TargetPath -ine (Join-Path $dir 'runtime\pythonw.exe') -or
        $shortcut.WorkingDirectory -ine $dir -or $shortcut.Arguments -cne '-E -s -X utf8 -m adha_pro') {
        throw 'The Start-menu shortcut does not launch the installed application.'
    }

    # A Windows venv may spawn a second pythonw process; don't rely on a
    # PID returned by launching the .lnk. Look for a new app window in this session.
    $sessionId = (Get-Process -Id $PID).SessionId
    $prior = @(Get-Process -Name pythonw -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id)
    Start-Process -FilePath $linkPath
    $app = Wait-ForResult 'the ADHA Pro desktop window (dismiss the welcome prompt if shown)' 90 {
        Get-Process -Name pythonw -ErrorAction SilentlyContinue |
            Where-Object { $_.SessionId -eq $sessionId -and $_.Id -notin $prior -and $_.Responding -and
                $_.MainWindowTitle -match '^(Android Driver Health Auditor Pro|ADHA Pro .+)$' } |
            Select-Object -First 1
    }
    Write-Host "PASS [$Scenario]: real setup, private Python, Start-menu shortcut, and GUI ($($app.MainWindowTitle))."
    Write-Host "Installer SHA-256: $((Get-FileHash -LiteralPath $installerPath -Algorithm SHA256).Hash)"
} catch {
    Write-Warning "Setup log (inspect locally): $log"
    throw
}
