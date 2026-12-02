$ErrorActionPreference = 'Stop'
$root = Split-Path (Split-Path $PSScriptRoot)
$stage = Join-Path ([IO.Path]::GetTempPath()) ([guid]::NewGuid().ToString())
$payload = Join-Path $stage 'payload'
$out = Join-Path $root 'dist/electron/RPA-Sandbox-windows-x64.msi'
$packaging = Join-Path $root 'desktop/packaging'
function Run([string]$exe, [string[]]$arguments) {
    & $exe @arguments
    if ($LASTEXITCODE -ne 0) { throw "$exe exited with $LASTEXITCODE" }
}
try {
    New-Item -ItemType Directory -Path $stage | Out-Null
    Run node @("$PSScriptRoot/package-desktop.cjs", $payload)
    $version = (Get-Content "$payload/resources/app/package.json" -Raw | ConvertFrom-Json).version
    Run "$payload/resources/python/python.exe" @('-I','-c','from PIL import Image; import sys; Image.open(sys.argv[1]).save(sys.argv[2], sizes=[(n,n) for n in (16,24,32,48,64,128)])',"$payload/resources/icon.png","$stage/desktop.ico")
    $bin = Join-Path $env:WIX 'bin'
    Run python @("$packaging/wix_files.py",$payload,"$stage/files.wxs",'--electron')
    Run "$bin/candle.exe" @('-nologo','-arch','x64',"-dAppIcon=$stage/desktop.ico","-dAppVersion=$version",'-out',"$stage\","$PSScriptRoot/installer.wxs","$stage/files.wxs")
    New-Item -Force -ItemType Directory (Split-Path $out) | Out-Null
    Run "$bin/light.exe" @('-nologo','-out',$out,"$stage/installer.wixobj","$stage/files.wixobj")
} finally {
    if (Test-Path $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }
}
