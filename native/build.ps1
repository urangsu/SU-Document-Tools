# Build on a development machine with Git, the .NET 10 SDK and approved NuGet sources.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root 'build/filee-src'
$output = Join-Path $root 'Filee'
if ((Test-Path $source) -or (Test-Path $output)) {
    throw "Use a clean source tree. Existing Filee data and source are preserved."
}
$revision = '9b9653ccd1a894c733f452b8b487d6acc26b9ea5'
git init $source
if ($LASTEXITCODE) { throw 'git init failed' }
git -C $source fetch --depth 1 https://github.com/KnifeLemon/Filee.git $revision
if ($LASTEXITCODE) { throw 'Filee checkout failed' }
git -C $source checkout --detach FETCH_HEAD
if ($LASTEXITCODE) { throw 'Filee revision unavailable' }
git -C $source apply (Join-Path $PSScriptRoot 'filee-su.patch')
if ($LASTEXITCODE) { throw 'Filee integration patch failed' }
dotnet run --project (Join-Path $PSScriptRoot 'smoke/Smoke.csproj') "-p:FileeSource=$source"
if ($LASTEXITCODE) { throw 'Gesture smoke test failed' }
dotnet publish (Join-Path $source 'src/Filee.App/Filee.App.csproj') -c Release -r win-x64 --self-contained true -o $output
if ($LASTEXITCODE) { throw 'Windows publish failed' }
New-Item -ItemType File -Path (Join-Path $output 'filee.portable') | Out-Null
Copy-Item (Join-Path $source 'LICENSE') $output
Copy-Item (Join-Path $source 'THIRD-PARTY-NOTICES.md') $output
