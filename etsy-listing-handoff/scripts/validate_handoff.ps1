param(
    [Parameter(Mandatory = $true)][string]$ProductRoot,
    [Parameter(Mandatory = $true)][string]$ListingUnit
)
$ErrorActionPreference = 'Stop'
$python = if ($env:PYTHON) { $env:PYTHON } else { 'python' }
& $python (Join-Path $PSScriptRoot 'validate_handoff.py') --product-root $ProductRoot --listing-unit $ListingUnit
exit $LASTEXITCODE
