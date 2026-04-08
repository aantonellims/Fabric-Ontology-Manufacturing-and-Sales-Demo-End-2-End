"""Configuration validation for Operations Agent and Foundry Agent deploy scripts.

Validates config.json sections before deployment to fail fast with descriptive errors.
"""

from typing import Any


class ConfigValidationError(Exception):
    """Raised when config.json validation fails."""
    pass


def validate_kql_database(config: dict) -> None:
    """Validate kqlDatabase section exists and has required fields.
    
    Raises:
        ConfigValidationError: If kqlDatabase.id is missing
    """
    kql = config.get("kqlDatabase", {})
    if not kql.get("id"):
        raise ConfigValidationError(
            "Missing kqlDatabase.id in config.json. "
            "Deploy 001-ontology-e2e first to create the KQL database."
        )


def validate_operations_agent_thresholds(config: dict) -> None:
    """Validate operationsAgent.thresholds section.
    
    Validates:
    - temperature_max > 0
    - oee_min in range 0.0 to 1.0
    - yield_min in range 0.0 to 1.0
    - downtime_max_minutes > 0
    
    Raises:
        ConfigValidationError: If any threshold is invalid
    """
    ops = config.get("operationsAgent", {})
    thresholds = ops.get("thresholds", {})
    
    # Use defaults if thresholds section is missing
    if not thresholds:
        return  # Will use script defaults
    
    # Validate temperature_max
    temp_max = thresholds.get("temperature_max")
    if temp_max is not None and temp_max <= 0:
        raise ConfigValidationError(
            f"operationsAgent.thresholds.temperature_max must be > 0, got {temp_max}"
        )
    
    # Validate oee_min
    oee_min = thresholds.get("oee_min")
    if oee_min is not None and (oee_min < 0.0 or oee_min > 1.0):
        raise ConfigValidationError(
            f"operationsAgent.thresholds.oee_min must be between 0.0 and 1.0, got {oee_min}"
        )
    
    # Validate yield_min
    yield_min = thresholds.get("yield_min")
    if yield_min is not None and (yield_min < 0.0 or yield_min > 1.0):
        raise ConfigValidationError(
            f"operationsAgent.thresholds.yield_min must be between 0.0 and 1.0, got {yield_min}"
        )
    
    # Validate downtime_max_minutes
    downtime_max = thresholds.get("downtime_max_minutes")
    if downtime_max is not None and downtime_max <= 0:
        raise ConfigValidationError(
            f"operationsAgent.thresholds.downtime_max_minutes must be > 0, got {downtime_max}"
        )


def validate_foundry_agent_config(config: dict) -> None:
    """Validate foundryAgent section for deployment.
    
    Validates:
    - projectEndpoint is a valid URL
    - model is non-empty
    - fabricConnectionId is non-empty (required for fabric_dataagent_preview tool)
    
    Raises:
        ConfigValidationError: If any required field is invalid
    """
    foundry = config.get("foundryAgent", {})
    
    # Validate projectEndpoint
    endpoint = foundry.get("projectEndpoint")
    if not endpoint:
        raise ConfigValidationError(
            "Missing foundryAgent.projectEndpoint in config.json. "
            "Set this to your Azure AI Foundry project endpoint URL."
        )
    if not endpoint.startswith("https://"):
        raise ConfigValidationError(
            f"foundryAgent.projectEndpoint must be a valid HTTPS URL, got: {endpoint}"
        )
    
    # Validate model
    model = foundry.get("model")
    if not model:
        raise ConfigValidationError(
            "Missing foundryAgent.model in config.json. "
            "Set this to your deployed model name (e.g., 'gpt-4o')."
        )
    
    # Validate fabricConnectionId
    connection_id = foundry.get("fabricConnectionId")
    if not connection_id:
        raise ConfigValidationError(
            "Missing foundryAgent.fabricConnectionId in config.json. "
            "Create a Microsoft Fabric connection in the Foundry portal → Connected Resources, "
            "then copy the connection ID here."
        )


def validate_for_operations_agent(config: dict) -> None:
    """Validate config for Operations Agent deployment.
    
    Checks:
    - kqlDatabase.id exists (data source)
    - operationsAgent.thresholds are valid (if present)
    
    Raises:
        ConfigValidationError: If validation fails
    """
    validate_kql_database(config)
    validate_operations_agent_thresholds(config)
    
    # Validate workspace ID
    ws = config.get("workspace", {})
    if not ws.get("id"):
        raise ConfigValidationError(
            "Missing workspace.id in config.json. "
            "Deploy 001-ontology-e2e first to create the workspace."
        )


def validate_for_foundry_agent(config: dict) -> None:
    """Validate config for Foundry Agent deployment.
    
    Checks:
    - foundryAgent section is complete
    
    Raises:
        ConfigValidationError: If validation fails
    """
    validate_foundry_agent_config(config)


def get_thresholds_with_defaults(config: dict) -> dict:
    """Get threshold values with fallback defaults.
    
    Defaults:
    - temperature_max: 1100
    - downtime_max_minutes: 150
    - oee_min: 0.75
    - yield_min: 0.85
    - fault_statuses: ["Fault", "Maintenance"]
    
    Args:
        config: Full config.json dict
    
    Returns:
        Thresholds dict with defaults applied for missing values
    """
    defaults = {
        "temperature_max": 1100,
        "downtime_max_minutes": 150,
        "oee_min": 0.75,
        "yield_min": 0.85,
        "fault_statuses": ["Fault", "Maintenance"]
    }
    
    ops = config.get("operationsAgent", {})
    thresholds = ops.get("thresholds", {})
    
    result = {}
    for key, default_value in defaults.items():
        result[key] = thresholds.get(key, default_value)
    
    return result
