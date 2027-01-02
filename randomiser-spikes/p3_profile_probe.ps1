# Copyright (c) 2027, AaronLeoCooper
# BSD 3-Clause License: see LICENSE in the repository root.
# PowerShell 7, Windows, after a Release build of Launcher.Core.
using namespace Fm4StaticRecomp.Launcher.Core.Profiles
using namespace Fm4StaticRecomp.Launcher.Core.Platform
using namespace Fm4StaticRecomp.Launcher.Core.Install
using namespace Fm4StaticRecomp.Launcher.Core.Updates

$ErrorActionPreference = 'Stop'
Set-StrictMode -Version Latest
$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..')).Path
Add-Type -LiteralPath (Join-Path $root 'launcher/Fm4StaticRecomp.Launcher.Core/bin/Release/net8.0/Fm4StaticRecomp.Launcher.Core.dll')
$folder = Join-Path $root ('.local/randomiser/persistence/' + [guid]::NewGuid().ToString('N'))
$layout = [InstallLayout]::new((Join-Path $folder 'data'))
$platform = [Platforms]::Current
$store = [ProfileStore]::new($layout, $platform, 'vanilla')
[void][IO.Directory]::CreateDirectory($layout.Content)
[IO.File]::WriteAllText((Join-Path $layout.Content 'content-probe'), 'skip')
$profile = $store.Create('Initial')
$id = [ProfileStore]::SaveXuid
$xuid = Join-Path $profile.User $id
[void][IO.Directory]::CreateDirectory((Join-Path $xuid '4D530910/00000001'))
[IO.File]::WriteAllText((Join-Path $xuid '4D530910/00000001/probe'), 'synthetic')
$marker = "seed = 'Initial'`npending = [8, 5, 2]`n"
$nested = Join-Path $id 'randomiser.toml'
[IO.File]::WriteAllText((Join-Path $profile.User 'randomiser.toml'), $marker)
[IO.File]::WriteAllText((Join-Path $profile.User $nested), $marker + "# nested`n")

function Test-OfferMarkers([string]$Path, [string]$Phase, [bool]$ExpectRoot = $true) {
    $file = Join-Path $Path 'randomiser.toml'
    $found = [IO.File]::Exists($file)
    if ($found -ne $ExpectRoot -or ($found -and [IO.File]::ReadAllText($file) -cne $marker)) {
        throw "Unexpected user-root marker at $Phase"
    }
    if ([IO.File]::ReadAllText((Join-Path $Path $nested)) -cne ($marker + "# nested`n")) {
        throw "Changed XUID marker at $Phase"
    }
    if ([IO.File]::ReadAllText((Join-Path $Path "$id/4D530910/00000001/probe")) -cne 'synthetic') {
        throw "Changed save at $Phase"
    }
    Write-Output "$Phase | user root = $found | XUID = True"
}

$renamed = $store.Rename($profile.Id, 'Other', 'Other')
Test-OfferMarkers $renamed.User 'Rename'
$archive = [SaveBackup]::Create($renamed, $layout.Backups, '0.4.0', $platform)
$restored = Join-Path $folder 'restore'
[IO.Compression.ZipFile]::ExtractToDirectory($archive, $restored)
Test-OfferMarkers $restored 'Extract backup'
if (Test-Path -LiteralPath (Join-Path $restored ([ProfileStore]::ContentFolderName))) { throw 'Unexpected content' }
Test-OfferMarkers ($store.Import($renamed.Folder, 'Whole', 'vanilla', $null)).User 'Stamped profile'
Test-OfferMarkers ($store.Import($restored, 'Restore', 'vanilla', $null)).User 'Extracted folder passed directly'
Test-OfferMarkers ($store.Import($xuid, 'Single', 'vanilla', $null)).User 'XUID only' $false

# Mirror the single-candidate branch of PickSaveFolderAsync for an extracted backup.
$candidates = [ProfileStore]::ImportCandidates($restored)
if ($null -ne [ProfileStore]::StampedGame($restored) -or $candidates.Count -ne 1) { throw 'Unexpected picker input' }
Test-OfferMarkers ($store.Import($candidates[0], 'Picked', 'vanilla', $null)).User 'Picker candidate' $false

# Force an ID collision on a synthetic move. Leave the source copy intact.
$target = [InstallLayout]::new($layout.Root)
$target.SavesRoot = Join-Path $folder 'moved'
$destination = [ProfileStore]::new($target, $platform, 'vanilla')
$existing = $destination.Create('Initial')
if ($existing.Id -ne $renamed.Id) { throw 'Expected collision' }
$move = [SavesFolder]::Copy($layout, $target, $platform)
$copy = @($destination.List() | Where-Object Id -eq ($profile.Id + '-2'))
if ($copy.Count -ne 1) { throw 'Missing moved profile' }
Test-OfferMarkers $copy[0].User 'Saves folder copy with ID collision'
if (Test-Path -LiteralPath (Join-Path $existing.User $nested)) { throw 'Marker leaked to existing profile' }
$movedZip = @(Get-ChildItem -LiteralPath $target.Backups -Filter '*.zip')
if ($movedZip.Count -ne 1 -or -not [SaveBackup]::IsBackupOf($movedZip[0].Name, $copy[0].Id)) {
    throw 'Moved backup belongs to the wrong profile'
}
Write-Output "Synthetic fixtures in $folder"
