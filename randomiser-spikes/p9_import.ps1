# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
# Offline Windows probe for private, closed backup fixtures. No player input paths.
using namespace Fm4StaticRecomp.Launcher.Core.Profiles
using namespace Fm4StaticRecomp.Launcher.Core.Platform
using namespace Fm4StaticRecomp.Launcher.Core.Install
using namespace Fm4StaticRecomp.Launcher.Core.Updates

param([switch]$Synthetic)

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Add-Type -LiteralPath (Join-Path $root 'launcher/Fm4StaticRecomp.Launcher.Core/bin/Release/net8.0/Fm4StaticRecomp.Launcher.Core.dll')
$folder = Join-Path $root ('.local/randomiser/p9/' + [guid]::NewGuid().ToString('N'))
$layout = [InstallLayout]::new((Join-Path $folder 'data'))
$platform = [Platforms]::Current
$store = [ProfileStore]::new($layout, $platform, 'vanilla')
[void][IO.Directory]::CreateDirectory($layout.Content)
$id = [ProfileStore]::SaveXuid
$other = 'E000000000000002'
$save = '4D530910/00000001/ForzaProfile'
$history = 'randomiser.toml'
$binding = 'p9-backup.txt'
$marker = "seed = 'Café'`nversion = 1`nused = [7,8,9,10]`npending = [9,10,8]`n"

function Get-BackupBinding([string]$UserRoot, [string]$Xuid) {
    # For this probe a backup is bound to a known, reconciled snapshot. Recompute
    # this only when creating a backup, never to bless a mismatched import.
    $parts = @('P9-v1', $Xuid.ToUpperInvariant())
    foreach ($name in @($history, "$Xuid/$save/ForzaProfile", "$Xuid/$save/PlayerDatabase")) {
        $path = Join-Path $UserRoot $name
        if (-not [IO.File]::Exists($path) -or (Get-Item -LiteralPath $path).Length -eq 0) {
            throw "Missing snapshot file $name"
        }
        $parts += (Get-FileHash -LiteralPath $path -Algorithm SHA256).Hash
    }
    return $parts -join "`n"
}

function Import-SelectedBackup([string]$UserRoot, [string]$Selected) {
    # Keep the explicit user root alongside the picker result. Only plain,
    # immediate children from this probe's own extracted backups are in scope.
    $xuid = Split-Path -Leaf $Selected
    if ($Selected -notin [ProfileStore]::ImportCandidates($UserRoot) -or
        $Selected -ne (Join-Path $UserRoot $xuid)) { throw 'Unexpected candidate' }
    $manifest = Join-Path $UserRoot $binding
    if (-not [IO.File]::Exists($manifest)) { throw 'Missing binding' }
    $expected = [IO.File]::ReadAllText($manifest)
    $stage = Join-Path $folder ([guid]::NewGuid().ToString('N'))
    [void][IO.Directory]::CreateDirectory($stage)
    Copy-Item -LiteralPath $Selected -Destination (Join-Path $stage $xuid) -Recurse
    if (-not [IO.File]::Exists((Join-Path $UserRoot $history))) { throw 'Missing history' }
    Copy-Item -LiteralPath (Join-Path $UserRoot $history) -Destination $stage
    if ($expected -cne (Get-BackupBinding $stage $xuid)) { throw 'Snapshot mismatch' }
    return $store.Import($stage, 'Restored', 'vanilla', $null)
}

function Test-Refusal([string]$Source, [string]$Xuid, [string]$Reason) {
    $count = $store.List().Count
    try {
        [void](Import-SelectedBackup $Source (Join-Path $Source $Xuid))
        throw 'Import unexpectedly succeeded'
    } catch {
        if (-not $_.Exception.Message.StartsWith($Reason)) { throw }
    }
    if ($store.List().Count -ne $count) { throw 'Failed import created a visible profile' }
    Write-Output "Blocked $Reason in $(Split-Path -Leaf $Source)"
}

function Test-ImportedBackup($Profile, [string]$Xuid, [string]$Expected) {
    if (($Profile.Xuid ?? $id) -ne $Xuid -or
        [ProfileStore]::ImportCandidates($Profile.User).Count -ne 1 -or
        (Get-BackupBinding $Profile.User $Xuid) -cne $Expected -or
        [IO.File]::ReadAllText((Join-Path $Profile.User $history)) -cne $marker -or
        [IO.File]::Exists((Join-Path $Profile.User $binding)) -or
        [IO.File]::Exists((Join-Path $Profile.User 'unrelated'))) { throw 'Incorrect import' }
    $imported = Join-Path $Profile.User $Xuid
    $files = [IO.Directory]::GetFiles($source, '*', 'AllDirectories')
    if ([IO.Directory]::GetFiles($imported, '*', 'AllDirectories').Length -ne $files.Length) {
        throw 'Imported file count changed'
    }
    foreach ($file in $files) {
        $copy = Join-Path $imported ([IO.Path]::GetRelativePath($source, $file))
        if ((Get-FileHash -LiteralPath $copy).Hash -ne (Get-FileHash -LiteralPath $file).Hash) {
            throw 'Imported save differs'
        }
    }
}

$profile = $store.Create('Initial')
$source = Join-Path $profile.User $id
$fixture = Join-Path $root ".local/randomiser/live/snapshots/secondPicker/user/$id"
if (-not $Synthetic -and (Test-Path -LiteralPath $fixture -PathType Container)) {
    Copy-Item -LiteralPath $fixture -Destination $source -Recurse
    Write-Output 'Using private secondPicker save with synthetic history'
} else {
    [void][IO.Directory]::CreateDirectory((Join-Path $source $save))
    foreach ($file in @('ForzaProfile','PlayerDatabase')) {
        [IO.File]::WriteAllText((Join-Path $source "$save/$file"), "synthetic $file")
    }
    Write-Output 'Using synthetic save and history'
}
[IO.File]::WriteAllText((Join-Path $profile.User $history), $marker)
$original = Get-BackupBinding $profile.User $id
[IO.File]::WriteAllText((Join-Path $profile.User $binding), $original)
[IO.File]::WriteAllText((Join-Path $profile.User 'unrelated'), 'omit me')
$archive = [SaveBackup]::Create($profile, $layout.Backups, '0.4.0', $platform)
$one = Join-Path $folder 'one'
[IO.Compression.ZipFile]::ExtractToDirectory($archive, $one)
$picks = [ProfileStore]::ImportCandidates($one)
if ($picks.Count -ne 1 -or $null -ne [ProfileStore]::StampedGame($one)) { throw 'Unexpected picker input' }
$baseline = $store.Import($picks[0], 'Control', 'vanilla', $null)
if ([IO.File]::Exists((Join-Path $baseline.User $history))) { throw 'Revisit P3, picker now preserves history' }
$single = Import-SelectedBackup $one $picks[0]
Test-ImportedBackup $single $id $original
Write-Output 'Picker control omitted history. Explicit single-candidate import kept it.'

$multi = Join-Path $folder 'multi'
Copy-Item -LiteralPath $one -Destination $multi -Recurse
Copy-Item -LiteralPath (Join-Path $one $id) -Destination (Join-Path $multi $other) -Recurse
if ([ProfileStore]::ImportCandidates($multi).Count -ne 2) { throw 'Missing second candidate' }
Test-Refusal $multi $other 'Snapshot mismatch'
$selected = Import-SelectedBackup $multi (Join-Path $multi $id)
Test-ImportedBackup $selected $id $original
if ($selected.Id -eq $single.Id) { throw 'Colliding name overwrote the first import' }
# Independently prepare a fixture whose marker belongs to a non-default XUID.
$foreign = Get-BackupBinding $multi $other
[IO.File]::WriteAllText((Join-Path $multi $binding), $foreign)
Test-Refusal $multi $id 'Snapshot mismatch'
Test-ImportedBackup (Import-SelectedBackup $multi (Join-Path $multi $other)) $other $foreign
Write-Output 'Both XUIDs imported independently with matching bindings'

foreach ($path in @($history, $binding, "$id/$save/ForzaProfile", "$id/$save/PlayerDatabase")) {
    $name = Split-Path -Leaf $path
    $broken = Join-Path $folder "partial-$name"
    Copy-Item -LiteralPath $one -Destination $broken -Recurse
    $file = Join-Path $broken $path
    $bytes = [IO.File]::ReadAllBytes($file)
    $bytes[-1] = $bytes[-1] -bxor 1
    [IO.File]::WriteAllBytes($file, $bytes)
    Test-Refusal $broken $id 'Snapshot mismatch'
    [IO.File]::WriteAllBytes($file, $bytes[0..7])
    Test-Refusal $broken $id 'Snapshot mismatch'
    [IO.File]::Move($file, "$file.incomplete")
    Test-Refusal $broken $id 'Missing'
}
Test-ImportedBackup $single $id $original
if ((Get-BackupBinding $profile.User $id) -cne $original) { throw 'Source changed' }
Write-Output "Passed. Private fixtures in $folder"
