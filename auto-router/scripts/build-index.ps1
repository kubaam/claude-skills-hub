<#
.SYNOPSIS
  Scans every skill and hub module under the shared skills root, validates frontmatter,
  and regenerates auto-router/INDEX.md (deterministic, sorted, UTF-8 without BOM).
.PARAMETER Root
  Skills root. Defaults to the parent of this skill (~/.claude/skills, shared with Antigravity via junction).
.PARAMETER Check
  Validate only; exit 1 on any error without writing INDEX.md.
#>
[CmdletBinding()]
param(
    [string]$Root,
    [switch]$Check
)
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
# Windows PowerShell 5.1 leaves $PSScriptRoot empty inside param defaults, so resolve here.
if (-not $Root) { $Root = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path }
if (-not (Test-Path -LiteralPath $Root -PathType Container)) { throw "build-index: skills root not found: $Root" }

$utf8 = [System.Text.UTF8Encoding]::new($false)
$maxDescription = 1024
$errors = [System.Collections.Generic.List[string]]::new()
$warnings = [System.Collections.Generic.List[string]]::new()

function Read-Frontmatter {
    param([Parameter(Mandatory)][string]$Path)
    $text = [System.IO.File]::ReadAllText($Path, $utf8)
    $m = [regex]::Match($text, '\A\uFEFF?---\r?\n(?<fm>.*?)\r?\n---', 'Singleline')
    if (-not $m.Success) { return $null }
    $fm = $m.Groups['fm'].Value
    $name = $null; $desc = $null
    $nm = [regex]::Match($fm, '(?m)^name:\s*"?(?<v>[^"\r\n]+?)"?\s*$')
    if ($nm.Success) { $name = $nm.Groups['v'].Value.Trim() }
    $folded = [regex]::Match($fm, '(?ms)^description:\s*>-?\s*\r?\n(?<v>(?:[ \t]+.*?(?:\r?\n|\z))+)')
    if ($folded.Success) {
        $desc = (($folded.Groups['v'].Value -split '\r?\n') | ForEach-Object { $_.Trim() } | Where-Object { $_ }) -join ' '
    } else {
        $dm = [regex]::Match($fm, '(?m)^description:\s*(?<v>.+)$')
        if ($dm.Success) {
            $desc = $dm.Groups['v'].Value.Trim()
            if ($desc.Length -ge 2 -and $desc.StartsWith('"') -and $desc.EndsWith('"')) {
                $desc = $desc.Substring(1, $desc.Length - 2).Replace('\"', '"')
            }
        }
    }
    [pscustomobject]@{ Name = $name; Description = $desc; Text = $text }
}

function Test-Skill {
    param([string]$Path, [string]$ExpectedName, [string]$Label, [bool]$Strict)
    $fm = Read-Frontmatter -Path $Path
    if ($null -eq $fm) { $errors.Add("$Label : missing YAML frontmatter ($Path)"); return $null }
    if ($fm.Text.Contains([char]0xFFFD)) { $errors.Add("$Label : contains U+FFFD replacement char (broken encoding) ($Path)") }
    if (-not $fm.Description) { $errors.Add("$Label : missing description ($Path)"); return $null }
    if ($fm.Description.Length -gt $maxDescription) { $errors.Add("$Label : description $($fm.Description.Length) chars > $maxDescription") }
    if ($Strict) {
        if ($fm.Name -ne $ExpectedName) { $errors.Add("$Label : name '$($fm.Name)' != folder '$ExpectedName'") }
        if ($fm.Description -notmatch '(?i)\b(use (when|for|this)|auto-use|triggers?|invoke)') {
            $warnings.Add("$Label : description has no explicit trigger phrase (Use when / Auto-use)")
        }
    }
    $fm
}

$skillDirs = Get-ChildItem -LiteralPath $Root -Directory | Where-Object { $_.Name -notmatch '^[._]' } | Sort-Object Name
$rows = [System.Collections.Generic.List[string]]::new()
$moduleCount = 0

foreach ($dir in $skillDirs) {
    $skillMd = Join-Path $dir.FullName 'SKILL.md'
    if (-not (Test-Path -LiteralPath $skillMd)) { $warnings.Add("$($dir.Name) : no SKILL.md, skipped"); continue }
    $fm = Test-Skill -Path $skillMd -ExpectedName $dir.Name -Label $dir.Name -Strict $true
    if ($null -eq $fm) { continue }
    $rows.Add("## ``$($dir.Name)``")
    $rows.Add('')
    $rows.Add($fm.Description.Replace('|', '/'))
    $modulesDir = Join-Path $dir.FullName 'modules'
    if (Test-Path -LiteralPath $modulesDir) {
        $mods = Get-ChildItem -LiteralPath $modulesDir -Directory | Sort-Object Name
        $modRows = [System.Collections.Generic.List[string]]::new()
        foreach ($mod in $mods) {
            $modMd = Join-Path $mod.FullName 'SKILL.md'
            if (-not (Test-Path -LiteralPath $modMd)) { continue }
            $mfm = Test-Skill -Path $modMd -ExpectedName $mod.Name -Label "$($dir.Name)/$($mod.Name)" -Strict $false
            if ($null -eq $mfm) { continue }
            $short = $mfm.Description -replace '\s+', ' '
            if ($short.Length -gt 110 -and $mfm.Text -notmatch '(?m)^family: true') { $short = $short.Substring(0, 107).TrimEnd() + '...' }
            $modRows.Add("| ``$($mod.Name)`` | $($short.Replace('|', '/')) |")
            $moduleCount++
        }
        if ($modRows.Count -gt 0) {
            $rows.Add('')
            $rows.Add("| Module (``$($dir.Name)/modules/<m>/SKILL.md``) | Use for |")
            $rows.Add('|---|---|')
            $rows.AddRange($modRows)
        }
    }
    $rows.Add('')
}

foreach ($w in $warnings) { Write-Warning $w }
if ($errors.Count -gt 0) {
    foreach ($e in $errors) { Write-Error -Message $e -ErrorAction Continue }
    throw "build-index: $($errors.Count) validation error(s) under $Root"
}

$header = @(
    '# Skill index (generated)',
    '',
    "Generated by ``auto-router/scripts/build-index.ps1``. Do not edit by hand; re-run the script after adding or changing a skill.",
    '',
    "Skills: $(@($skillDirs).Count) top-level, $moduleCount hub modules. Root: ``~/.claude/skills`` (= ``~/.gemini/config/skills`` junction).",
    ''
)
$content = ($header + $rows) -join "`n"
$out = Join-Path $PSScriptRoot '..\INDEX.md'
if ($Check) { Write-Output "OK: $(@($skillDirs).Count) skills, $moduleCount modules valid"; exit 0 }
[System.IO.File]::WriteAllText([System.IO.Path]::GetFullPath($out), $content + "`n", $utf8)
Write-Output "Wrote INDEX.md: $(@($skillDirs).Count) skills, $moduleCount modules, $($warnings.Count) warning(s)"
