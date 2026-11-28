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
    Run python @("$packaging/stage.py", "$payload/resources")
    Run "$env:WINDIR/Microsoft.NET/Framework64/v4.0.30319/csc.exe" @('/nologo','/target:winexe','/platform:x64','/reference:System.Windows.Forms.dll',"/out:$payload/RPA-Sandbox.exe","$packaging/Launcher.cs")
    $bin = Join-Path $env:WIX 'bin'
    Run python @("$packaging/wix_files.py",$payload,"$stage/files.wxs")
    Run "$bin/candle.exe" @('-nologo','-arch','x64',"-dPayload=$payload",'-out',"$stage\","$packaging/installer.wxs","$stage/files.wxs")
    New-Item -Force -Type Directory (Split-Path $out) | Out-Null
    Run "$bin/light.exe" @('-nologo','-out',$out,"$stage/installer.wixobj","$stage/files.wixobj")
} finally {
    if (Test-Path $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
