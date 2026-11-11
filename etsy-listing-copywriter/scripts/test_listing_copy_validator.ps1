$ErrorActionPreference = 'Stop'
$python = if ($env:PYTHON) { $env:PYTHON } else { 'python' }
$suite = Join-Path (Split-Path -Parent (Split-Path -Parent $PSScriptRoot)) 'etsy-product-developer\scripts\test_contracts.py'
& $python $suite ListingCopyTests
exit $LASTEXITCODE
