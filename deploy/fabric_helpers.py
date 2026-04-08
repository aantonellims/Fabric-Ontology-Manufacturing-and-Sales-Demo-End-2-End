"""Fabric REST API helpers for deploy scripts.

Provides reusable functions for:
- Authentication (DefaultAzureCredential)
- Create-or-update item semantics
- Long-running operation (LRO) handling
- Base64 encoding for item definitions

Used by: deploy_operations_agent.py, deploy_foundry_agent.py
"""

import base64
import json
import time
import urllib.request
import urllib.error
from typing import Any, Optional

from azure.identity import DefaultAzureCredential


def get_fabric_token() -> str:
    """Get access token for Fabric REST API using DefaultAzureCredential."""
    credential = DefaultAzureCredential()
    token = credential.get_token("https://api.fabric.microsoft.com/.default")
    return token.token


def get_fabric_headers(token: str) -> dict[str, str]:
    """Build standard headers for Fabric REST API calls."""
    return {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json"
    }


def b64_encode(obj: Any) -> str:
    """Base64-encode a Python object as JSON for Fabric item definitions."""
    json_str = json.dumps(obj, indent=2)
    return base64.b64encode(json_str.encode("utf-8")).decode("utf-8")


def b64_decode(encoded: str) -> Any:
    """Decode a Base64-encoded JSON string back to a Python object."""
    json_str = base64.b64decode(encoded).decode("utf-8")
    return json.loads(json_str)


def fabric_get(url: str, headers: dict[str, str]) -> dict:
    """Perform a GET request to the Fabric REST API."""
    req = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(req) as resp:
        return json.loads(resp.read() or b"{}")


def fabric_post(url: str, body: dict, headers: dict[str, str]) -> dict:
    """Perform a POST request to the Fabric REST API with LRO handling.
    
    Handles:
    - 200 OK (immediate success)
    - 201 Created (immediate success)
    - 202 Accepted (long-running operation)
    """
    data = json.dumps(body).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers=headers, method="POST")
    
    try:
        with urllib.request.urlopen(req) as resp:
            if resp.status in (200, 201):
                return json.loads(resp.read() or b"{}")
            # 202 with headers
            location = resp.headers.get("Location", "")
            retry_after = int(resp.headers.get("Retry-After", "10"))
    except urllib.error.HTTPError as exc:
        if exc.code == 202:
            location = exc.headers.get("Location", "")
            retry_after = int(exc.headers.get("Retry-After", "10"))
        else:
            error_body = exc.read().decode() if exc.fp else ""
            print(f"HTTP {exc.code}: {error_body[:500]}")
            raise
    
    # Handle long-running operation
    if location:
        return _poll_lro(location, headers, retry_after)
    
    return {}


def _poll_lro(location: str, headers: dict[str, str], initial_delay: int = 10) -> dict:
    """Poll a long-running operation until completion."""
    time.sleep(initial_delay)
    
    for _ in range(60):  # Max 5 minutes
        req = urllib.request.Request(location, headers=headers, method="GET")
        with urllib.request.urlopen(req) as resp:
            result = json.loads(resp.read())
            status = result.get("status", "")
            
            if status == "Succeeded":
                return result
            if status == "Failed":
                error = result.get("error", {})
                print(f"LRO Failed: {error}")
                raise RuntimeError(f"Operation failed: {error}")
            
        time.sleep(5)
    
    raise TimeoutError("Long-running operation timed out after 5 minutes")


def find_item_by_name(
    workspace_id: str,
    item_type: str,
    display_name: str,
    headers: dict[str, str],
    api_base: str = "https://api.fabric.microsoft.com/v1"
) -> Optional[dict]:
    """Find a Fabric item by type and display name.
    
    Args:
        workspace_id: Fabric workspace ID
        item_type: Item type (e.g., "OperationsAgent", "DataAgent")
        display_name: Item display name to match
        headers: Request headers with auth token
        api_base: Fabric API base URL
    
    Returns:
        Item dict if found, None otherwise
    """
    url = f"{api_base}/workspaces/{workspace_id}/items?type={item_type}"
    result = fabric_get(url, headers)
    
    for item in result.get("value", []):
        if item.get("displayName") == display_name:
            return item
    
    return None


def create_item(
    workspace_id: str,
    item_type: str,
    display_name: str,
    definition_parts: list[dict],
    headers: dict[str, str],
    api_base: str = "https://api.fabric.microsoft.com/v1",
    definition_format: str | None = None,
    description: str | None = None,
    skip_inline_definition: bool = False,
) -> dict:
    """Create a new Fabric item with the given definition.
    
    Args:
        skip_inline_definition: If True, create without definition (then call update_item_definition).
                               Required for OperationsAgent which doesn't accept inline definition.
    """
    url = f"{api_base}/workspaces/{workspace_id}/items"
    body = {
        "type": item_type,
        "displayName": display_name,
    }
    if not skip_inline_definition:
        definition = {"parts": definition_parts}
        if definition_format:
            definition["format"] = definition_format
        body["definition"] = definition
    if description:
        body["description"] = description
    return fabric_post(url, body, headers)


def update_item_definition(
    workspace_id: str,
    item_id: str,
    definition_parts: list[dict],
    headers: dict[str, str],
    api_base: str = "https://api.fabric.microsoft.com/v1",
    definition_format: str | None = None,
) -> dict:
    """Update an existing Fabric item's definition.
    
    Args:
        workspace_id: Fabric workspace ID
        item_id: Existing item ID
        definition_parts: List of definition parts
        headers: Request headers with auth token
        api_base: Fabric API base URL
        definition_format: Optional definition format (e.g., "OperationsAgentV1")
    
    Returns:
        Update operation response
    """
    url = f"{api_base}/workspaces/{workspace_id}/items/{item_id}/updateDefinition"
    definition = {"parts": definition_parts}
    if definition_format:
        definition["format"] = definition_format
    body = {"definition": definition}
    return fabric_post(url, body, headers)


def create_or_update_item(
    workspace_id: str,
    item_type: str,
    display_name: str,
    definition_parts: list[dict],
    headers: dict[str, str],
    api_base: str = "https://api.fabric.microsoft.com/v1",
    definition_format: str | None = None,
    description: str | None = None,
    skip_inline_definition: bool = False,
) -> tuple[str, bool]:
    """Create or update a Fabric item with idempotent semantics.
    
    Args:
        skip_inline_definition: If True, create item first then update definition.
                               Required for OperationsAgent which doesn't accept inline definition.
    """
    existing = find_item_by_name(workspace_id, item_type, display_name, headers, api_base)
    
    if existing:
        item_id = existing["id"]
        print(f"Updating existing {item_type}: {display_name} ({item_id})")
        update_item_definition(workspace_id, item_id, definition_parts, headers, api_base, definition_format)
        return item_id, False
    else:
        print(f"Creating new {item_type}: {display_name}")
        result = create_item(
            workspace_id, item_type, display_name, definition_parts, headers, 
            api_base, definition_format, description, skip_inline_definition
        )
        item_id = result.get("id", "")
        
        # For items that don't support inline definition, update after create
        if skip_inline_definition and item_id:
            print(f"Updating definition for {display_name} ({item_id})")
            update_item_definition(workspace_id, item_id, definition_parts, headers, api_base, definition_format)
        
        return item_id, True


def get_item_definition(
    workspace_id: str,
    item_id: str,
    headers: dict[str, str],
    api_base: str = "https://api.fabric.microsoft.com/v1"
) -> dict:
    """Get the definition of a Fabric item.
    
    Args:
        workspace_id: Fabric workspace ID
        item_id: Item ID
        headers: Request headers with auth token
        api_base: Fabric API base URL
    
    Returns:
        Item definition with parts
    """
    url = f"{api_base}/workspaces/{workspace_id}/items/{item_id}/getDefinition"
    return fabric_post(url, {}, headers)
