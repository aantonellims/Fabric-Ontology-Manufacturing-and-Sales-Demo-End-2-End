<#
.SYNOPSIS
    Deploy the RTI Dashboard to the Fabric workspace.

.DESCRIPTION
    Creates or updates a KQL Dashboard item with 4 tiles:
    Live Telemetry, Equipment Health, Alert Timeline, OEE Benchmarking.
    Reads dashboard definition from ontologies/<domain>/dashboard/dashboard-definition.json.

.PARAMETER OntologyPath
    Path to the ontology folder (default: ontologies/SaintGobain)

.PARAMETER Validate
    If specified, runs test_dashboard.py after deployment.

.EXAMPLE
    .\deploy\Deploy-RTIDashboard.ps1 -OntologyPath "ontologies/SaintGobain"
    .\deploy\Deploy-RTIDashboard.ps1 -Validate
#>

param(
    [string]$OntologyPath = "ontologies/SaintGobain",
    [switch]$Validate
)

$ErrorActionPreference = "Stop"

Import-Module (Join-Path $PSScriptRoot "FabricHelpers.psm1") -Force

$configPath = Join-Path $OntologyPath "config.json"
if (-not (Test-Path $configPath)) {
    Write-Error "Config not found: $configPath"
    exit 1
}

$config = Get-Content $configPath | ConvertFrom-Json
if (-not $config.kqlDatabase.id) {
    Write-Error "kqlDatabase.id not set. Run Deploy-Infrastructure.ps1 first."
    exit 1
}

Write-Host "=== Deploying RTI Dashboard ===" -ForegroundColor Cyan
python deploy/deploy_rti_dashboard.py

if ($Validate) {
    Write-Host "`n=== Validating Dashboard ===" -ForegroundColor Cyan
    python tests/test_dashboard.py
}
