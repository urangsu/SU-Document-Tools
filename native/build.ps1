# Developer build. All SU desktop sources live in this repository.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$localSdk = Join-Path $root '.tools/dotnet'
if (Test-Path (Join-Path $localSdk 'dotnet.exe')) {
    $env:DOTNET_ROOT = $localSdk
    $env:PATH = "$localSdk;$env:PATH"
}
$source = Join-Path $PSScriptRoot 'desktop'
$output = Join-Path $root 'build/SU-Docs-RC'
dotnet run --project (Join-Path $PSScriptRoot 'smoke/Smoke.csproj') "-p:FileeSource=$source"
if ($LASTEXITCODE) { throw 'Desktop smoke test failed' }
dotnet build (Join-Path $source 'src/Filee.App/Filee.App.csproj') -c Release -r win-x64 -o $output
if ($LASTEXITCODE) { throw 'Desktop build failed' }
Copy-Item (Join-Path $output 'Filee.exe') (Join-Path $output 'SU-Docs.exe') -Force
$staged = Join-Path $root 'build/SU-Docs-1.0-RC'
if (Test-Path "$staged/engines/rhwp/rhwp.exe") {
    foreach ($engine in @('pandoc','upscayl-bin','rhwp','7zip')) {
        $from = Join-Path $staged "engines/$engine"
        if (Test-Path $from) {
            New-Item -ItemType Directory "$output/engines/$engine" -Force | Out-Null
            Copy-Item "$from/*" "$output/engines/$engine" -Recurse -Force
        }
    }
    New-Item -ItemType Directory "$output/data/engines" -Force | Out-Null
    Copy-Item "$staged/data/engines/upscale-models" "$output/data/engines" -Recurse -Force
}
foreach ($name in @('filee.portable' ,'su.development','su.office')) {
    New-Item -ItemType File -Path (Join-Path $output $name) -Force | Out-Null
}
