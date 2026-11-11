# Codex / image2 local image-generation environment template
# Copy the commands you need into PowerShell, replace placeholders locally, and do not save real keys in skill files.

# Temporary setting for the current PowerShell window:
$env:OPENAI_API_KEY = "<your API key>"
$env:OPENAI_BASE_URL = "<your API base URL, optional, usually ending with /v1>"

# Permanent setting for the current Windows user:
[Environment]::SetEnvironmentVariable("OPENAI_API_KEY", "<your API key>", "User")
[Environment]::SetEnvironmentVariable("OPENAI_BASE_URL", "<your API base URL, optional, usually ending with /v1>", "User")

# Verification without printing secrets:
Test-Path Env:\OPENAI_API_KEY
Test-Path Env:\OPENAI_BASE_URL
