# ULTRA-HYBRID render (Windows PowerShell). Double-click render.bat, or: powershell -ExecutionPolicy Bypass -File render.ps1
# Pick a video -> hard gates -> preview (540x960) or full HD (1080x1920) on YOUR computer -> master + QA when a mix exists.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
function Fail($msg) { Write-Host $msg -ForegroundColor Red; Read-Host 'Press Enter to close'; exit 1 }
if (-not (Get-Command node -ErrorAction SilentlyContinue)) { Fail 'Install Node.js LTS (winget install OpenJS.NodeJS.LTS), then run this again.' }
if (-not (Test-Path 'node_modules/remotion')) {
  Write-Host 'First run: installing (a few minutes)...'
  npm ci --no-audit --no-fund; if ($LASTEXITCODE -ne 0) { Fail 'npm ci failed. Send this window to Claude.' }
}
$vids = @(Get-ChildItem -Directory 'src/videos' | Where-Object { $_.Name -match '^[0-9]' } | Sort-Object Name | ForEach-Object Name)
if ($vids.Count -eq 0) { Fail 'No videos in src/videos (folders must start with a number, e.g. 02_my_story).' }
Write-Host 'Videos:'; for ($i = 0; $i -lt $vids.Count; $i++) { Write-Host ("  {0}) {1}" -f ($i + 1), $vids[$i]) }
$n = 1
if ($vids.Count -gt 1) {
  $raw = Read-Host 'Which video?'
  if (-not [int]::TryParse($raw, [ref]$n) -or $n -lt 1 -or $n -gt $vids.Count) { Fail "Pick a number from 1 to $($vids.Count)." }
}
$env:VIDEO = $vids[$n - 1]
Write-Host '== checks ==' -ForegroundColor Cyan
npx tsx --tsconfig "src/videos/$env:VIDEO/tsconfig.json" src/engine/check/gates.ts
if ($LASTEXITCODE -ne 0) { Fail 'CHECKS FAILED - send this window to Claude.' }
Write-Host '1) Preview (540x960)   2) Full HD (1080x1920)   3) Basic look preview (no post, fastest)'
$c = Read-Host 'Choose 1, 2 or 3'
switch ($c) { '2' { $comp = 'Video'; $suf = 'full' } '3' { $comp = 'Basic'; $suf = 'basic' } default { $comp = 'Preview'; $suf = 'preview' } }
New-Item -ItemType Directory -Force -Path out | Out-Null
$f = "out/$($env:VIDEO)_$suf.mp4"; $k = 2
while (Test-Path $f) { $f = "out/$($env:VIDEO)_${suf}_v$k.mp4"; $k++ }   # never overwrite a version
$gl = if ($env:REMOTION_GL) { $env:REMOTION_GL } else { 'angle' }
npx remotion render src/index.ts $comp $f --codec h264 --concurrency=2 --gl=$gl
if ($LASTEXITCODE -ne 0) { Fail 'Render failed. Send this window to Claude.' }
Write-Host "Saved: $f" -ForegroundColor Green
$mix = "work/$($env:VIDEO)/mix_raw.wav"
if (Test-Path $mix) {
  $py = if (Get-Command python -ErrorAction SilentlyContinue) { 'python' } else { 'py' }
  & $py tools/finish.py $f $mix "$($env:VIDEO)_$suf" --outdir out
  if ($LASTEXITCODE -eq 2) { Write-Host 'QA found hard fails (see above). Send this window to Claude.' -ForegroundColor Yellow }
}
Invoke-Item out
Read-Host 'Done. Press Enter to close'
