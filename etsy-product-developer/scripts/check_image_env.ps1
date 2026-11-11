param(
    [switch]$Quiet
)

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$localConfig = Join-Path (Split-Path -Parent $scriptDir) 'config\image_env.local.ps1'
$localConfigExists = Test-Path -LiteralPath $localConfig
$loadedLocalConfig = $false

if ($localConfigExists) {
    $needsLocalConfig = [string]::IsNullOrWhiteSpace($env:OPENAI_API_KEY) -or [string]::IsNullOrWhiteSpace($env:OPENAI_BASE_URL)
    if ($needsLocalConfig) {
        . $localConfig
        $loadedLocalConfig = $true
    }
}

$hasKey = -not [string]::IsNullOrWhiteSpace($env:OPENAI_API_KEY)
$hasBaseUrl = -not [string]::IsNullOrWhiteSpace($env:OPENAI_BASE_URL)

if (-not $Quiet) {
    Write-Output ("Local private config present: " + $localConfigExists)
    Write-Output ("Local private config loaded: " + $loadedLocalConfig)
    Write-Output ("OPENAI_API_KEY set: " + $hasKey)
    Write-Output ("OPENAI_BASE_URL set: " + $hasBaseUrl)

    if ($hasBaseUrl) {
        $baseUrlLooksValid = $env:OPENAI_BASE_URL -match '^https?://.+/v1/?$'
        Write-Output ("OPENAI_BASE_URL looks like /v1 endpoint: " + $baseUrlLooksValid)
    }

    if (-not $hasKey) {
        Write-Output "Missing OPENAI_API_KEY. Set it in the current shell or user environment before running image2."
    }
}

if ($hasKey) {
    exit 0
}

exit 1
