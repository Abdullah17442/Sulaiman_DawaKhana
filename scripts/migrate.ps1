<#
.SYNOPSIS
    Load .env and run Atlas schema/migration commands for GeneralDoctor AI.
.EXAMPLE
    .\scripts\migrate.ps1 -Env neon_dev -Action status
    .\scripts\migrate.ps1 -Env neon_dev -Action apply
    .\scripts\migrate.ps1 -Env neon_dev -Action diff -Name init
#>
param(
    [ValidateSet("local", "neon_dev", "neon_branch", "neon_prod")]
    [string]$Env = "neon_dev",

    [ValidateSet("status", "inspect", "diff", "apply", "schema-apply", "validate")]
    [string]$Action = "status",

    [string]$Name = ""
)

$ErrorActionPreference = "Stop"

if (Test-Path ".env") {
    Get-Content ".env" | Where-Object { $_ -match '^[^#].*=' } | ForEach-Object {
        $k, $v = $_ -split '=', 2
        $val = $v.Trim()
        if ($val -ne "") {
            [Environment]::SetEnvironmentVariable($k.Trim(), $val, "Process")
        }
    }
}

if (-not (Get-Command atlas -ErrorAction SilentlyContinue)) {
    $fallbackAtlas = "$env:LOCALAPPDATA\Programs\atlas\atlas.exe"
    if (Test-Path $fallbackAtlas) {
        Set-Alias -Name atlas -Value $fallbackAtlas -Scope Script
    } else {
        Write-Error "Atlas CLI is not installed. See docs/DATABASE_ATLAS_NEON.md for install instructions."
        exit 1
    }
}

switch ($Action) {
    "status"       { atlas migrate status --env $Env }
    "inspect"      { atlas schema inspect --env $Env --format "{{ sql . }}" }
    "validate"     { atlas migrate validate --env $Env }
    "apply"        { atlas migrate apply --env $Env }
    "schema-apply" { atlas schema apply --env $Env --auto-approve }
    "diff" {
        if (-not $Name) {
            Write-Error "-Name is required for diff (e.g. -Name init_schema)"
            exit 1
        }
        atlas migrate diff $Name --env $Env
    }
}
