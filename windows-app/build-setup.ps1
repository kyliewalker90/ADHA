$ErrorActionPreference = "Stop"
Set-Location -LiteralPath $PSScriptRoot
New-Item -ItemType Directory -Force -Path outputs,work | Out-Null
$ErrorActionPreference='Stop'
$exe=Join-Path (Get-Location) 'outputs\ADHAPro-Setup.exe'
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll /out:$exe Setup.cs
if ($LASTEXITCODE -ne 0){exit 1}
$fixture=Join-Path (Get-Location) ('work\fixture-'+[guid]::NewGuid().ToString('N'))
$p=Start-Process -FilePath $exe -ArgumentList '/test',('"' + $fixture + '"') -WindowStyle Hidden -Wait -PassThru
if ($p.ExitCode -ne 0) { throw "Extraction test failed" }
Get-FileHash $exe | Format-List
Get-ChildItem -Recurse $fixture | Select-Object Name