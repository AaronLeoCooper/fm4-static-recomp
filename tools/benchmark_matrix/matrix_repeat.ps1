# Copyright (c) 2026, i2kiselev
# BSD 3-Clause License: see LICENSE in the repository root.
# Windows launcher installs. All mutable game state lives in a new run folder.
[CmdletBinding()]
param(
    [string]$Install, [string]$Profile, [string]$PresentMon,
    [ValidateSet('current','native','double','triple','dlss')][string]$Preset='current',
    [ValidateRange(60,240)][int]$Fps=60,
    [ValidateRange(1,10)][int]$Runs=3,
    [ValidateRange(2,15)][int]$Warmup=5,
    [ValidateRange(8,30)][int]$Seconds=12,
    [string]$Baseline, [string]$Compare, [switch]$Doctor
)
$ErrorActionPreference='Stop'
if (!$IsWindows -or $PSVersionTable.PSVersion.Major -lt 7) {throw 'Use PowerShell 7 on Windows'}
$project=(Resolve-Path "$PSScriptRoot/../..").Path
$store=Join-Path $project '.local/benchmarks'
$python=(Get-Command python -CommandType Application | Select-Object -First 1).Source
& $python -c 'import sys;sys.exit(sys.version_info < (3,10))'
if ($LASTEXITCODE) {throw 'Python 3.10+ required'}
if (!$Install) {
    $locations=@($env:FM4_INSTALL,(Get-Location).Path) + @(Get-PSDrive -PSProvider FileSystem | ForEach-Object {Join-Path $_.Root 'FM4'})
    $found=@($locations | Where-Object {$_ -and (Test-Path -LiteralPath (Join-Path $_ 'data/setup-state.json'))} | ForEach-Object {(Resolve-Path -LiteralPath $_).Path} | Sort-Object -Unique)
    if ($found.Count -ne 1) {throw 'Specify -Install with one FM4 launcher directory'}
    $Install=$found[0]
}
$data=(Resolve-Path -LiteralPath (Join-Path $Install 'data')).Path
$setup=Get-Content -Raw -LiteralPath "$data/setup-state.json" | ConvertFrom-Json
$version=$setup.built_versions | Where-Object {$_ -match '^\d+\.\d+\.\d+$' -and (Test-Path -LiteralPath "$data/source/$_/out/build/win-amd64-release/fm4_static_recomp.exe")} | Sort-Object {[version]$_} -Descending | Select-Object -First 1
if (!$version -or !(Test-Path -LiteralPath "$data/game/default.xex")) {throw 'No built FM4 release or game data'}
$exe="$data\source\$version\out\build\win-amd64-release\fm4_static_recomp.exe"
$profiles=@(Get-ChildItem -LiteralPath "$data/profiles" -Directory | Where-Object {(!$Profile -or $_.Name -eq $Profile) -and (Test-Path -LiteralPath "$($_.FullName)/user/B13EBABEBABEBABE")})
if ($profiles.Count -ne 1) {throw 'Select one initialized default-XUID profile with -Profile'}
$user=Join-Path $profiles[0].FullName 'user'
if (!$PresentMon) {
    $PresentMon=@("$project/PresentMon.exe","$project/../PresentMon.exe",$env:PRESENTMON_EXE,(Get-Command PresentMon.exe -ErrorAction SilentlyContinue).Source) | Where-Object {$_ -and (Test-Path -LiteralPath $_ -PathType Leaf)} | Select-Object -First 1
}
if (!$PresentMon) {throw 'Specify -PresentMon with the PresentMon 2.6.1 x64 executable'}
$PresentMon=(Resolve-Path -LiteralPath $PresentMon).Path
if ((Get-FileHash -LiteralPath $PresentMon).Hash -ne '809c339627136cb618b1c702a330045614d90bed42a9a4c74f0d817d8142845a') {throw 'Expected the official PresentMon 2.6.1 x64 standalone binary'}
$machine=[ordered]@{
    cpu=(Get-CimInstance Win32_Processor | Select-Object -First 1).Name.Trim()
    ram_gib=[math]::Round((Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory/1GB,1)
    os=(Get-CimInstance Win32_OperatingSystem | ForEach-Object {"$($_.Caption) $($_.BuildNumber)"})
    adapters=@(Get-CimInstance Win32_VideoController | Select-Object Name,DriverVersion)
}
$flags=@("--fm4_frame_rate=$Fps")
if ($Preset -ne 'current') {
    $scale=@{native=1;double=2;triple=3;dlss=1}[$Preset]
    $effect=if ($Preset -eq 'dlss') {'dlss'} else {'bilinear'}
    $flags+=@("--resolution_scale=$scale","--present_effect=$effect")
}
$settings=[ordered]@{
    game=$setup.game; mode=$setup.pfp4_mode; harder_ai=$setup.pfp4_harder_ai
    disc=$setup.disc1_release; preset=$Preset; fps=$Fps; warmup=$Warmup; seconds=$Seconds
    window='1280x720'; scenario='Quick Race'; collector='PresentMon 2.6.1 v1'
    graphics=@(Get-Content -LiteralPath "$data/config/graphics.toml" | Where-Object {$_ -match '^\w+\s*=\s*["\w.-]+\s*$'})
    graphics_hash=(Get-FileHash -LiteralPath "$data/config/graphics.toml").Hash
}
Write-Host "FM4 $version in $data | $($setup.game) | $Preset | $Fps FPS"
if ($Doctor) {$machine | ConvertTo-Json -Depth 5; return}
foreach ($name in @($Baseline,$Compare)) {
    if ($name -and $name -notmatch '^[a-zA-Z0-9_-]{1,48}$') {throw 'Invalid baseline name'}
}
if ($Baseline -and (Test-Path "$store/baselines/$Baseline.json")) {throw 'Baseline already exists'}
if ($Compare -and !(Test-Path "$store/baselines/$Compare.json")) {throw 'Unknown baseline'}
if (Get-Process fm4_static_recomp -ErrorAction SilentlyContinue) {throw 'Game already open'}
$batch="$project/.local/matrix"
New-Item -ItemType Directory -Path $batch -Force | Out-Null
Write-Host "Results $batch"
@{build=$version;hardware=$machine;settings=$settings;count=$Runs;started=(Get-Date).ToString('o')} | ConvertTo-Json -Depth 6 | Set-Content "$batch/metadata.json"
function Copy-PrivateFolder($source,$target) {
    if (!(Test-Path -LiteralPath $source)) {return}
    & robocopy.exe $source $target /E /XJ /R:0 /W:0 /MT:8 /NFL /NDL /NP /NJH /NJS | Out-Null
    if ($LASTEXITCODE -ge 8) {throw "Copy failed for $source"}
}
if (!(Test-Path "$batch/seed/graphics.toml")) {throw "Run matrix.ps1 first"}
$common=$batch
. "$project/tools/race.ps1"
function Get-RaceGame {
    if (!$script:gameProcess -or $script:gameProcess.HasExited) {throw 'Benchmark process exited'}
    $script:gameProcess
}
function Invoke-Sample([int]$Index) {
    $root=Join-Path $batch "run-$Index"
    $state="$root/state"
    $log="$state/logs/runtime.log"
    foreach ($sub in 'user','cache','logs','config','update') {New-Item -ItemType Directory -Path "$state/$sub" -Force | Out-Null}
    Copy-PrivateFolder "$common/seed/user" "$state/user"
    Copy-PrivateFolder "$common/seed/cache" "$state/cache"
    Copy-Item -LiteralPath "$common/seed/graphics.toml" -Destination "$state/config"
    if (Test-Path "$common/content") {
        New-Item -ItemType Junction -Path "$state/user/0000000000000000" -Target "$common/content" | Out-Null
    }
    $live="$state/live.input"
    Set-Content $live '# isolated benchmark' -Encoding ascii
    $script:gameProcess=$null
    $session={
        param($action,$value,$Hold,$Wait,$GameArguments)
        if ($action -eq 'start') {
            $info=[Diagnostics.ProcessStartInfo]::new($exe)
            $info.WorkingDirectory=Split-Path $exe
            $info.UseShellExecute=$false
            $info.Environment['FM4_STATIC_RECOMP_INPUT_SCRIPT']=$live
            $info.Environment['SDL_WINDOW_ACTIVATE_WHEN_SHOWN']='0'
            $options=@("--game_data_root=$data\game","--user_data_root=$state/user","--cache_root=$state/cache","--update_data_root=$state/update","--fm4_config_root=$state/config","--log_file=$log",'--fm4_language=en-GB','--fm4_skip_title_screen=false')+$flags+$GameArguments
            if ($setup.game -eq 'pfp4') {$options+='--fm4_car_min_substeps=6'}
            foreach ($opt in $options) {$info.ArgumentList.Add($opt)}
            $script:gameProcess=[Diagnostics.Process]::Start($info)
            $until=(Get-Date).AddSeconds(60)
            while (!(Test-Path $log)) {
                if ((Get-Date) -gt $until -or $script:gameProcess.HasExited) {throw 'No runtime log'}
                Start-Sleep -Milliseconds 250
            }
        } else {
            Hold-Control $value $Hold
            Start-Sleep -Seconds ($Wait+$Hold+0.3)
        }
    }
    try {
        Write-Host "[$Index/$Runs] Starting race at $(Get-Date -Format HH:mm:ss)"
        Start-Race
        Hold-Control 'RT=1' ($Seconds+$Warmup+6)
        $deadline=(Get-Date).AddSeconds(6)
        while (!(Select-String -LiteralPath $log -Pattern 'Scripted input: .*rt=255' -Quiet)) {
            if ((Get-Date) -gt $deadline) {throw 'No throttle confirmation'}
            Start-Sleep -Milliseconds 100
        }
        Start-Sleep -Seconds $Warmup
        $gameId=(Get-RaceGame).Id
        $start=Get-Date
        Write-Host "[$Index/$Runs] Capturing PID $gameId"
        & $PresentMon --process_id $gameId --session_name "FM4Bench$gameId" --timed $Seconds --terminate_after_timed --no_console_stats --v1_metrics --output_file "$root/capture.csv"
        if ($LASTEXITCODE) {throw 'PresentMon failed'}
        $null=Get-RaceGame
        @{pid=$gameId;started=$start.ToString('o');finished=(Get-Date).ToString('o')} | ConvertTo-Json | Set-Content "$root/window.json"
    } finally {
        if ($script:gameProcess -and !$script:gameProcess.HasExited) {
            [void]$script:gameProcess.CloseMainWindow()
            if (!$script:gameProcess.WaitForExit(6000)) {$script:gameProcess.Kill();$script:gameProcess.WaitForExit()}
        }
    }
}

$presets=@{B01='dlss';B02='native';B03='double';B04='triple';B05='dlss'}
$policy=$settings
$round=3
foreach ($sequence in 'B03 B01 B02 B04 B05','B02 B03 B01 B05 B04') {
    $round++
    foreach ($id in $sequence.Split(' ')) {
        $accepted=0
        foreach ($prev in (Get-ChildItem "$common/$id/run-*/capture.csv")) {
            $test=Import-Csv -LiteralPath $prev.FullName
            $nonmatch=$test | Where-Object {$_.Runtime -eq 'DXGI' -and ($_.AllowsTearing -ne '1' -or $_.SyncInterval -ne '0' -or $_.PresentMode -ne 'Hardware Composed: Independent Flip')} | Select-Object -First 1
            if (!$nonmatch -and $test.Count -gt 100) {$accepted++}
        }
        if ($accepted -ge 3) {continue}
        $Preset=$presets[$id]
        $Fps=if ($id -eq 'B01') {60} else {240}
        $scale=@{native=1;double=2;triple=3;dlss=1}[$Preset]
        $effect=if ($Preset -eq 'dlss') {'dlss'} else {'bilinear'}
        $flags=@("--fm4_frame_rate=$Fps","--resolution_scale=$scale","--present_effect=$effect","--vulkan_present_mode=immediate")
        $batch=Join-Path $common $id
        New-Item -ItemType Directory -Force -Path $batch | Out-Null
        $policy.fps=$Fps
        $policy.preset=$Preset
        $policy['overrides']=$flags
        $policy['display_hz']=(Get-CimInstance Win32_VideoController | Where-Object CurrentHorizontalResolution | Select-Object -First 1).CurrentRefreshRate
        if (!(Test-Path "$batch/metadata.json")) {
            @{build=$version;hardware=$machine;settings=$policy;count=3;started=(Get-Date).ToString('o')} | ConvertTo-Json -Depth 6 | Set-Content "$batch/metadata.json"
        }
        if (Test-Path "$batch/run-$round/window.json") {continue}
        if (Test-Path "$batch/run-$round") {throw "Incomplete existing run $batch $round"}
        if (Get-Process fm4_static_recomp -ErrorAction SilentlyContinue) {throw 'FM4 already running'}
        $entry="$id $round $(Get-Date -Format HH:mm:ss) $flags"
        Add-Content "$common/progress.txt" $entry
        Write-Host $entry
        try {
            Invoke-Sample $round
            $csv=Import-Csv "$batch/run-$round/capture.csv"
            $avg=1000/($csv | Measure-Object msBetweenPresents -Average).Average
            $line="$id $round done $(Get-Date -Format HH:mm:ss) $([math]::Round($avg,2)) FPS sync=$($csv[0].SyncInterval) Hz=$($policy.display_hz)"
            Add-Content "$common/progress.txt" $line
            Write-Host $line
            if ($id -eq 'B02' -and $round -eq 1 -and $avg -lt 103) {throw 'Review frame cap before continuing'}
        } catch {
            Add-Content "$common/progress.txt" "$id $round ERROR $_"
            throw
        }
    }
}
