$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot
$stage = Join-Path $PSScriptRoot 'installer-deps'
New-Item -ItemType Directory -Force $stage | Out-Null
$release = Invoke-RestMethod 'https://api.github.com/repos/kokolihapihvi/RockSniffer/releases/tags/v0.5.0'
$assets = @($release.assets | Where-Object { $_.name -match '\.zip$' -and $_.name -match 'RockSniffer' })
if ($assets.Count -ne 1) { throw 'Unexpected RockSniffer release assets; inspect official release before proceeding.' }
$zip = Join-Path $stage 'sniffer.zip'
Invoke-WebRequest $assets[0].browser_download_url -OutFile $zip
if ($assets[0].digest -match '^sha256:(.+)$') { if ((Get-FileHash $zip).Hash -ne $Matches[1]) { throw 'RockSniffer checksum mismatch' } }
$extract = Join-Path $stage 'extract'
if (Test-Path $extract) { Remove-Item $extract -Recurse -Force }
Expand-Archive $zip $extract
$exe = @(Get-ChildItem $extract -Recurse -Filter RockSniffer.exe)
if ($exe.Count -ne 1) { throw 'Unexpected RockSniffer archive layout' }
$sniffer = Join-Path $stage 'RockSniffer'
if (Test-Path $sniffer) { Remove-Item $sniffer -Recurse -Force }
Copy-Item $exe[0].Directory.FullName $sniffer -Recurse
Invoke-WebRequest 'https://raw.githubusercontent.com/kokolihapihvi/RockSniffer/v0.5.0/LICENSE' -OutFile (Join-Path $sniffer 'LICENSE-RockSniffer.txt')
$meta = Invoke-RestMethod 'https://builds.dotnet.microsoft.com/dotnet/release-metadata/8.0/releases.json'
$runtime = $meta.releases[0].runtime.files | Where-Object { $_.rid -eq 'win-x64' -and $_.name -match '\.exe$' } | Select-Object -First 1
if (!$runtime) { throw 'Runtime installer not found' }
$runtimePath = Join-Path $stage 'dotnet-runtime.exe'
Invoke-WebRequest $runtime.url -OutFile $runtimePath
if ((Get-FileHash $runtimePath -Algorithm SHA512).Hash -ne $runtime.hash) { throw 'Runtime checksum mismatch' }
if ((Get-AuthenticodeSignature $runtimePath).Status -ne 'Valid') { throw 'Runtime signature invalid' }
$wv = Join-Path $stage 'webview2.exe'
Invoke-WebRequest 'https://go.microsoft.com/fwlink/p/?LinkId=2124703' -OutFile $wv
$sig = Get-AuthenticodeSignature $wv
if ($sig.Status -ne 'Valid' -or $sig.SignerCertificate.Subject -notmatch 'Microsoft Corporation') { throw 'WebView2 installer signature invalid' }
$candidates = @()
if ($env:RLT_ISCC) { $candidates += $env:RLT_ISCC }
$cmd = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if ($cmd) { $candidates += $cmd.Source }
foreach ($base in @($env:ProgramFiles, ${env:ProgramFiles(x86)}, "$env:LOCALAPPDATA\Programs")) {
 if ($base) { foreach ($v in @(7,6)) { $candidates += (Join-Path $base "Inno Setup $v\ISCC.exe") } }
}
$iscc = $candidates | Where-Object { Test-Path $_ -PathType Leaf } | Select-Object -First 1
if (!$iscc) { throw 'Install Inno Setup 6 or 7, or set RLT_ISCC to the full ISCC.exe path.' }
# Record staged third-party binaries separately from the frozen RLT application.
& .buildenv\Scripts\python.exe audit_distribution.py $stage installer-dependency-inventory.json
if ($LASTEXITCODE -ne 0) { throw 'Dependency inventory failed' }
(Get-Item $iscc).VersionInfo | Select-Object FileVersion, ProductVersion | ConvertTo-Json | Set-Content installer-compiler-version.json
& $iscc RLT.iss
if ($LASTEXITCODE -ne 0) { throw 'Inno Setup compilation failed' }
