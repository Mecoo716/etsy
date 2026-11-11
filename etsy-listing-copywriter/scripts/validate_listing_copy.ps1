param(
    [Parameter(Mandatory = $true)][string]$Path,
    [string]$ExpectedSku
)
$ErrorActionPreference = 'Stop'
$python = if ($env:PYTHON) { $env:PYTHON } else { 'python' }
$scriptPath = Join-Path $PSScriptRoot 'validate_listing_copy.py'
$arguments = @($scriptPath, $Path)
if ($ExpectedSku) { $arguments += @('--expected-sku', $ExpectedSku) }
& $python @arguments
exit $LASTEXITCODE
