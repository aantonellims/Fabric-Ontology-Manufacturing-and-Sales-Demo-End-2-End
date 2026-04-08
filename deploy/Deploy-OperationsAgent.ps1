<#
.SYNOPSIS
    Deploy Fabric Operations Agent and optionally Foundry Agent.

.DESCRIPTION
    Orchestrates deployment of the three-tier agentic pipeline:
      Tier 1: Fabric Operations Agent (monitors KQL, triggers Power Automate)
      Tier 2: Power Automate flow (manual setup - see quickstart.md)
      Tier 3: Foundry Agent (intelligent analysis with Data Agent + KB tools)

    This script runs deploy_foundry_agent.py first (Tier 3), then
    deploy_operations_agent.py (Tier 1). Power Automate (Tier 2) requires
    manual configuration in the portal.

.PARAMETER OntologyPath
    Path to the ontology folder containing config.json.
    Default: "ontologies/SaintGobain"

.PARAMETER SkipFoundry
    Skip Foundry Agent deployment. Use when only updating Operations Agent.

.PARAMETER Validate
    Run validation tests after deployment.

.EXAMPLE
    .\deploy\Deploy-OperationsAgent.ps1

.EXAMPLE
    .\deploy\Deploy-OperationsAgent.ps1 -OntologyPath "ontologies/SaintGobain" -Validate

.EXAMPLE
    .\deploy\Deploy-OperationsAgent.ps1 -SkipFoundry

.NOTES
    Prerequisites:
    - Python 3.11+ with azure-identity, azure-ai-projects
    - Azure CLI authenticated (az login)
    - Fabric Operations Agent preview enabled on tenant
    - Foundry project created with model deployed
    - Fabric Data Agent published (manual step)
    - Foundry-Fabric connection created (manual step)
#>

[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [string]$OntologyPath = "ontologies/SaintGobain",

    [switch]$SkipFoundry,

    [switch]$Validate
)

$ErrorActionPreference = "Stop"

Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Deploy Operations Agent Pipeline" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""

# Verify ontology path exists
$configPath = Join-Path $OntologyPath "config.json"
if (-not (Test-Path $configPath)) {
    Write-Error "Config file not found: $configPath"
    exit 1
}
Write-Host "[✓] Config found: $configPath" -ForegroundColor Green

# Verify Python available
try {
    $pythonVersion = python --version 2>&1
    Write-Host "[✓] Python: $pythonVersion" -ForegroundColor Green
}
catch {
    Write-Error "Python not found. Install Python 3.11+ and add to PATH."
    exit 1
}

# Step 1: Deploy Foundry Agent (unless skipped)
if (-not $SkipFoundry) {
    Write-Host ""
    Write-Host "------------------------------------------------------------" -ForegroundColor Yellow
    Write-Host "  Step 1: Deploy Foundry Agent (Tier 3)" -ForegroundColor Yellow
    Write-Host "------------------------------------------------------------" -ForegroundColor Yellow
    Write-Host ""

    $foundryScript = "deploy/deploy_foundry_agent.py"
    if (-not (Test-Path $foundryScript)) {
        Write-Warning "Foundry Agent script not found: $foundryScript"
        Write-Warning "Skipping Foundry Agent deployment."
    }
    else {
        python $foundryScript
        if ($LASTEXITCODE -ne 0) {
            Write-Error "Foundry Agent deployment failed with exit code $LASTEXITCODE"
            exit $LASTEXITCODE
        }
        Write-Host "[✓] Foundry Agent deployed" -ForegroundColor Green
    }
}
else {
    Write-Host ""
    Write-Host "[→] Skipping Foundry Agent deployment (-SkipFoundry)" -ForegroundColor Yellow
}

# Step 2: Deploy Operations Agent
Write-Host ""
Write-Host "------------------------------------------------------------" -ForegroundColor Yellow
Write-Host "  Step 2: Deploy Operations Agent (Tier 1)" -ForegroundColor Yellow
Write-Host "------------------------------------------------------------" -ForegroundColor Yellow
Write-Host ""

$opsScript = "deploy/deploy_operations_agent.py"
if (-not (Test-Path $opsScript)) {
    Write-Error "Operations Agent script not found: $opsScript"
    exit 1
}

python $opsScript
if ($LASTEXITCODE -ne 0) {
    Write-Error "Operations Agent deployment failed with exit code $LASTEXITCODE"
    exit $LASTEXITCODE
}
Write-Host "[✓] Operations Agent deployed" -ForegroundColor Green

# Step 3: Validation (if requested)
if ($Validate) {
    Write-Host ""
    Write-Host "------------------------------------------------------------" -ForegroundColor Yellow
    Write-Host "  Step 3: Validation" -ForegroundColor Yellow
    Write-Host "------------------------------------------------------------" -ForegroundColor Yellow
    Write-Host ""

    $testOps = "tests/test_operations_agent.py"
    if (Test-Path $testOps) {
        Write-Host "Running Operations Agent tests..." -ForegroundColor Cyan
        python $testOps
        if ($LASTEXITCODE -ne 0) {
            Write-Warning "Operations Agent tests failed"
        }
    }

    if (-not $SkipFoundry) {
        $testFoundry = "tests/test_foundry_agent.py"
        if (Test-Path $testFoundry) {
            Write-Host ""
            Write-Host "Running Foundry Agent tests..." -ForegroundColor Cyan
            python $testFoundry
            if ($LASTEXITCODE -ne 0) {
                Write-Warning "Foundry Agent tests failed"
            }
        }
    }
}

# Summary
Write-Host ""
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host "  Deployment Complete" -ForegroundColor Cyan
Write-Host "============================================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Next steps:" -ForegroundColor White
Write-Host "  1. Configure Power Automate flow (manual)" -ForegroundColor Gray
Write-Host "     See: specs/002-operations-agent/quickstart.md Step 6" -ForegroundColor Gray
Write-Host ""
Write-Host "  2. Test end-to-end pipeline:" -ForegroundColor Gray
Write-Host "     python tests/test_e2e_pipeline.py" -ForegroundColor Gray
Write-Host ""
