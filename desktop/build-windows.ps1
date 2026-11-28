$ErrorActionPreference = 'Stop'
$root = Split-Path $PSScriptRoot
$stage = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$payload = Join-Path $stage 'payload'
$packaging = Join-Path $PSScriptRoot 'packaging'
$out = Join-Path $root 'dist/desktop/RPA-Sandbox-windows-x64.msi'
function Run([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe exited with $LASTEXITCODE" }
}
try {
    Run python @("$packaging\stage.py", "$payload\resources")
    Run python @('-c','from PIL import Image; import sys; Image.open(sys.argv[1]).save(sys.argv[2], sizes=[(n,n) for n in (16,24,32,48,64,128)])',"$payload\resources\icon.png","$stage\desktop.ico")
    Run "$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe" @('/nologo','/target:winexe','/platform:x64',"/win32icon:$stage\desktop.ico",'/reference:System.Windows.Forms.dll',"/out:$payload\RPA-Sandbox.exe","$packaging\Launcher.cs")
    $bin = Join-Path $env:WIX 'bin'
    Run python @("$packaging\wix_files.py",$payload,"$stage\files.wxs")
    Run "$bin\candle.exe" @('-nologo','-arch','x64',"-dAppIcon=$stage\desktop.ico",'-out',"$stage\","$packaging\installer.wxs","$stage\files.wxs")
    New-Item -Force -Type Directory (Split-Path $out) | Out-Null
    Run "$bin\light.exe" @('-nologo','-out',$out,"$stage\installer.wixobj","$stage\files.wixobj")
} finally {
    if (Test-Path $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
