# Developer build. All SU desktop sources live in this repository.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $PSScriptRoot 'desktop'
$output = Join-Path $root 'build/desktop'
dotnet run --project (Join-Path $PSScriptRoot 'smoke/Smoke.csproj') "-p:FileeSource=$source"
if ($LASTEXITCODE) { throw 'Desktop smoke test failed' }
dotnet build (Join-Path $source 'src/Filee.App/Filee.App.csproj') -c Release -r win-x64 -o $output
if ($LASTEXITCODE) { throw 'Desktop build failed' }
Copy-Item (Join-Path $output 'Filee.exe') (Join-Path $output 'SU-Docs.exe') -Force
foreach ($name in @('filee.portable','su.development')) {
    New-Item -ItemType File -Path (Join-Path $output $name) -Force | Out-Null
}
