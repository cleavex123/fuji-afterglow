param(
    [Parameter(Mandatory)][string]$VendorPackage,
    [Parameter(Mandatory)][string]$Destination
)

$ErrorActionPreference = 'Stop'
$vendor = (Resolve-Path -LiteralPath $VendorPackage).Path
$destinationPath = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Destination)
if (Test-Path -LiteralPath $destinationPath) {
    throw 'Choose a new destination directory. Existing packages are never overwritten.'
}

$firmwareDir = Join-Path $PSScriptRoot '../firmware'
$manifest = Get-Content -LiteralPath (Join-Path $firmwareDir 'manifest.json') -Raw | ConvertFrom-Json
$original = Join-Path $vendor 'firmware.bin'
$modified = Join-Path $firmwareDir $manifest.artifact
function Assert-FirmwareHash($Path, $Hash) {
    if ((Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -ne $Hash) {
        throw "Unexpected SHA-256 for $Path"
    }
}
Assert-FirmwareHash $original $manifest.source_sha256
Assert-FirmwareHash $modified $manifest.candidate_sha256

$required = @('FWUpdate.exe', 'info.ini', 'Buttons.xml', 'Skins.xml', 'skins')
foreach ($name in $required) {
    if (!(Test-Path -LiteralPath (Join-Path $vendor $name))) {
        throw "Missing $name. Point VendorPackage at the folder containing the original FWUpdate.exe and firmware.bin."
    }
}

[void](New-Item -ItemType Directory -Path $destinationPath)
foreach ($name in ($required + @('devcon_32.exe', 'devcon_64.exe'))) {
    $source = Join-Path $vendor $name
    if (Test-Path -LiteralPath $source) {
        Copy-Item -LiteralPath $source -Destination (Join-Path $destinationPath $name) -Recurse
    }
}
$prepared = Join-Path $destinationPath 'firmware.bin'
Copy-Item -LiteralPath $modified -Destination $prepared
Assert-FirmwareHash $prepared $manifest.candidate_sha256
Write-Output "Prepared R3 package: $destinationPath"
