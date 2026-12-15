[CmdletBinding()]
param([string]$RxdkRoot = $env:RXDK360)
$ErrorActionPreference = 'Stop'
if (-not $RxdkRoot) { throw 'Set RXDK360 or pass -RxdkRoot.' }
$rxdk = (Resolve-Path -LiteralPath $RxdkRoot).Path
$modern = Join-Path $rxdk 'modern'
$legacy = Join-Path $rxdk 'legacy'
$vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio\Installer\vswhere.exe'
$msbuild = & $vswhere -latest -products '*' -requires Microsoft.Component.MSBuild -find 'MSBuild\**\Bin\MSBuild.exe' | Select-Object -First 1
if (-not $msbuild) { throw 'MSBuild is unavailable.' }
$root = Split-Path $PSScriptRoot -Parent
$out = Join-Path $root '.local\console-component'
New-Item -ItemType Directory -Force -Path $out | Out-Null
$props = @(
    '/p:Configuration=Release', '/p:Platform=Xbox 360',
    "/p:OutDir=$out/", "/p:IntDir=$out/obj/",
    "/p:RxdkInstallDir=$rxdk/", "/p:XDKInstallDir=$legacy/",
    "/p:RxdkModernRoot=$modern", "/p:RxdkClangRoot=$modern",
    '/p:RxdkModernXdkHeaders=true', '/p:RxdkClangXdkHeaders=true',
    "/p:RxdkClangPath=$modern\bin\clang.exe", "/p:RxdkLldPath=$modern\bin\ld.lld.exe",
    "/p:RxdkXexToolPath=$modern\bin\XexTool.exe",
    "/p:RxdkXdkIncludeDir=$legacy\include\xbox", "/p:RxdkXdkLibDir=$legacy\lib",
    "/p:RxdkXboxLibDir=$legacy\lib/", "/p:RxdkLibcDir=$modern\lib", "/p:RxdkCoffDir=$modern\lib",
    "/p:RxdkPicolibcInc=$modern\include\picolibc", "/p:RxdkConfigInc=$modern\include\config",
    "/p:RxdkLibcxxInc=$modern\include\libcxx", "/p:RxdkLibcxxabiInc=$modern\include\libcxxabi"
)
& $msbuild (Join-Path $PSScriptRoot 'NebulahCompanion.vcxproj') /t:Rebuild @props /v:minimal
if ($LASTEXITCODE -ne 0) { throw 'Companion XEX build failed.' }
$xex = Join-Path $out 'NebulahCompanion.xex'
if (-not (Test-Path -LiteralPath $xex)) { throw 'Build produced no XEX.' }
$bytes = [IO.File]::ReadAllBytes($xex)
if ($bytes.Length -lt 24 -or [Text.Encoding]::ASCII.GetString($bytes, 0, 4) -ne 'XEX2') { throw 'Output has no XEX2 header.' }
Get-FileHash -LiteralPath $xex -Algorithm SHA256 | Select-Object Path, Hash

