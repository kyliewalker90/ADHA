$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
python -m pip install -r requirements.txt pyinstaller
pyinstaller --noconfirm adha.spec
Write-Host "Built dist\ADHAPro\ADHAPro.exe"
