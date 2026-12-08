param(
    [ValidateSet('Plan', 'ArchiveCopy', 'RemoveAfterVerifiedBackup')]
    [string]$Action = 'Plan',
    [string]$ArchiveRoot,
    [switch]$Execute
)

$ErrorActionPreference = 'Stop'
$AppRoot = (Resolve-Path (Join-Path $PSScriptRoot '..\..')).Path.TrimEnd('\')
$RelativeTargets = @(
    'datasets\rdd',
    'datasets\concretecrack',
    'datasets\crackforest',
    'datasets\CrackForest-dataset-master.zip',
    'ml\runs',
    'ml\data'
)

function Get-ContainedPath([string]$Root, [string]$Relative) {
    $candidate = [IO.Path]::GetFullPath((Join-Path $Root $Relative))
    $prefix = $Root.TrimEnd('\') + '\'
    if (-not $candidate.StartsWith($prefix, [StringComparison]::OrdinalIgnoreCase)) {
        throw "Refusing path outside the application folder: $candidate"
    }
    return $candidate
}

function Get-FileMap([string]$Path) {
    $map = @{}
    if (Test-Path -LiteralPath $Path -PathType Leaf) {
        $map[(Split-Path -Leaf $Path)] = (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash
    } else {
        $root = (Resolve-Path -LiteralPath $Path).Path.TrimEnd('\')
        Get-ChildItem -LiteralPath $root -Force -File -Recurse | ForEach-Object {
            $relative = $_.FullName.Substring($root.Length).TrimStart('\')
            $map[$relative] = (Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256).Hash
        }
    }
    return $map
}

$targets = foreach ($relative in $RelativeTargets) {
    $source = Get-ContainedPath $AppRoot $relative
    if (Test-Path -LiteralPath $source) {
        $sourceItem = Get-Item -LiteralPath $source -Force
        if ($sourceItem.LinkType) {
            throw "Refusing a symbolic-link or junction source: $source"
        }
        $nestedReparse = if ($Action -ne 'Plan' -and $sourceItem.PSIsContainer) {
            Get-ChildItem -LiteralPath $source -Force -Recurse | Where-Object {
                $_.LinkType
            } | Select-Object -First 1
        }
        if ($nestedReparse) { throw "Refusing a target containing a symbolic link or junction: $($nestedReparse.FullName)" }
        $files = if ((Get-Item -LiteralPath $source).PSIsContainer) {
            Get-ChildItem -LiteralPath $source -Force -File -Recurse
        } else { @(Get-Item -LiteralPath $source) }
        [PSCustomObject]@{
            Relative = $relative
            Source = $source
            Bytes = ($files | Measure-Object -Property Length -Sum).Sum
            Files = ($files | Measure-Object).Count
        }
    }
}

Write-Host "Storage action: $Action (dry run unless -Execute is supplied)"
$targets | Format-Table Relative, Files, @{Label='GiB';Expression={[math]::Round($_.Bytes / 1GB, 3)}}
if ($Action -eq 'Plan' -or -not $Execute) {
    Write-Host 'No files were copied, moved, or deleted.'
    Write-Host 'For a verified Drive backup: run ArchiveCopy with -ArchiveRoot, inspect its output, then run RemoveAfterVerifiedBackup separately.'
    exit 0
}

if (-not $ArchiveRoot) { throw '-ArchiveRoot must point to a verified Google Drive sync folder for archive/removal actions.' }
$ArchiveRoot = [IO.Path]::GetFullPath($ArchiveRoot)
if ($ArchiveRoot.StartsWith($AppRoot + '\', [StringComparison]::OrdinalIgnoreCase)) {
    throw 'ArchiveRoot must be outside the application folder.'
}

if ($Action -eq 'ArchiveCopy') {
    Write-Host 'This copies the selected public datasets and ML experiment data to Drive; source files remain in place.'
    $confirmation = Read-Host 'Type ARCHIVE COPY to continue'
    if ($confirmation -cne 'ARCHIVE COPY') { throw 'Confirmation did not match; nothing was copied.' }
    New-Item -ItemType Directory -Force -Path $ArchiveRoot | Out-Null
    foreach ($target in $targets) {
        $destination = Get-ContainedPath $ArchiveRoot $target.Relative
        if (Test-Path -LiteralPath $destination) { throw "Backup destination already exists; refusing overwrite: $destination" }
        $parent = Split-Path -Parent $destination
        New-Item -ItemType Directory -Force -Path $parent | Out-Null
        Copy-Item -LiteralPath $target.Source -Destination $destination -Recurse
        $sourceMap = Get-FileMap $target.Source
        $backupMap = Get-FileMap $destination
        if ($sourceMap.Count -ne $backupMap.Count) { throw "Backup file count mismatch for $($target.Relative); source was retained." }
        foreach ($name in $sourceMap.Keys) {
            if (-not $backupMap.ContainsKey($name) -or $sourceMap[$name] -ne $backupMap[$name]) {
                throw "SHA-256 verification failed for $($target.Relative)\$name; source was retained."
            }
        }
        Write-Host "Verified backup: $($target.Relative)"
    }
    Write-Host 'All selected copies passed SHA-256 comparison. Source files remain untouched.'
    exit 0
}

Write-Host 'This permanently removes the allowlisted local source folders after comparing every file to the Drive copy.'
$confirmation = Read-Host 'Type REMOVE AFTER BACKUP to continue'
if ($confirmation -cne 'REMOVE AFTER BACKUP') { throw 'Confirmation did not match; nothing was removed.' }
foreach ($target in $targets) {
    $backup = Get-ContainedPath $ArchiveRoot $target.Relative
    if (-not (Test-Path -LiteralPath $backup)) { throw "Verified backup is missing: $backup" }
    $sourceMap = Get-FileMap $target.Source
    $backupMap = Get-FileMap $backup
    if ($sourceMap.Count -ne $backupMap.Count) { throw "Backup file count mismatch for $($target.Relative); refusing removal." }
    foreach ($name in $sourceMap.Keys) {
        if (-not $backupMap.ContainsKey($name) -or $sourceMap[$name] -ne $backupMap[$name]) {
            throw "SHA-256 verification failed for $($target.Relative)\$name; refusing removal."
        }
    }
}
foreach ($target in $targets) {
    $safe = Get-ContainedPath $AppRoot $target.Relative
    Remove-Item -LiteralPath $safe -Recurse -Force
    Write-Host "Removed verified local copy: $($target.Relative)"
}
