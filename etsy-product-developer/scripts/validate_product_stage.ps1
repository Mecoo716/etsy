param(
    [Parameter(Mandatory = $true)]
    [ValidateSet('product','theme','design','images','copy','video','handoff','all')]
    [string]$Stage,
    [Parameter(Mandatory = $true)]
    [string]$ProductRoot,
    [string]$ListingUnit,
    [ValidateSet('theme','direct')]
    [string]$Mode = 'theme',
    [switch]$SkipVideo
)

$ErrorActionPreference = 'Stop'
$pythonCommand = if ($env:PYTHON) { $env:PYTHON } else { 'python' }
$scriptPath = Join-Path $PSScriptRoot 'validate_product_stage.py'
$arguments = @($scriptPath, '--stage', $Stage, '--product-root', $ProductRoot, '--mode', $Mode)
if ($ListingUnit) { $arguments += @('--listing-unit', $ListingUnit) }
if ($SkipVideo) { $arguments += '--skip-video' }
& $pythonCommand @arguments
exit $LASTEXITCODE
