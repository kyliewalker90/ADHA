$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
New-Item -ItemType Directory -Force -Path outputs,work | Out-Null
$payload = Join-Path $PSScriptRoot 'work\payload.zip'
python build_payload.py $payload
if ($LASTEXITCODE) { throw 'Building the app payload failed.' }
$exe = Join-Path $PSScriptRoot 'work\ADHAPro-Setup.exe'
& "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" /nologo /target:winexe /platform:x64 /optimize+ /r:System.IO.Compression.dll /r:System.IO.Compression.FileSystem.dll "/resource:$payload,payload.zip" "/out:$exe" Setup.cs
if ($LASTEXITCODE) { throw 'Setup compilation failed.' }
python -c "import subprocess,tempfile,pathlib,sys; t=tempfile.TemporaryDirectory(); subprocess.run([sys.argv[1],'/test',str(pathlib.Path(t.name)/'fixture')],check=True); t.cleanup()" $exe
if ($LASTEXITCODE) { throw 'Installer payload or rollback test failed.' }
Copy-Item $exe outputs\ADHAPro-Setup.exe -Force
Get-FileHash outputs\ADHAPro-Setup.exe
