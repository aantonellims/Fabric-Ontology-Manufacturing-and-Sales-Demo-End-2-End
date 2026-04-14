# Contract: KQL Dashboard Definition

**Feature**: 003-rti-dashboard-simulator | **Date**: 2026-04-10

## Overview

The KQL Dashboard is deployed as a Fabric item of type `KQLDashboard`. The definition is a JSON payload that describes data sources, parameters, and tiles (panels). This contract defines the structure of `ontologies/SaintGobain/dashboard/dashboard-definition.json`.

## Fabric REST API Usage

### Create Dashboard
```
POST /v1/workspaces/{workspaceId}/items
Content-Type: application/json

{
    "type": "KQLDashboard",
    "displayName": "SG-RTI-Dashboard",
    "definition": {
        "parts": [
            {
                "path": "RealTimeDashboard.json",
                "payload": "<Base64-encoded dashboard JSON>",
                "payloadType": "InlineBase64"
            }
        ]
    }
}
```

### Update Dashboard
```
POST /v1/workspaces/{workspaceId}/items/{itemId}/updateDefinition
Content-Type: application/json

{
    "definition": {
        "parts": [
            {
                "path": "RealTimeDashboard.json",
                "payload": "<Base64-encoded dashboard JSON>",
                "payloadType": "InlineBase64"
            }
        ]
    }
}
```

## Dashboard Definition Schema

The `RealTimeDashboard.json` payload (before Base64 encoding):

```json
{
    "$schema": "https://developer.microsoft.com/json-schemas/fabric/item/report/definition/kqlDashboard/1.0.0/schema.json",
    "autoRefresh": {
        "enabled": true,
        "defaultRefreshRate": "00:01:00"
    },
    "dataSources": [
        {
            "id": "ds_eventhouse",
            "kind": "kusto",
            "scopeId": "{{kqlDatabaseId}}",
            "clusterUri": "{{queryServiceUri}}",
            "database": "{{databaseName}}"
        }
    ],
    "parameters": [
        {
            "id": "param_timeRange",
            "displayName": "Time Range",
            "type": "timerange",
            "defaultValue": "1h",
            "allowedValues": ["1h", "6h", "24h"]
        }
    ],
    "pages": [
        {
            "id": "page_main",
            "name": "Operations Overview",
            "tiles": [ "...see Tile Definitions below..." ]
        }
    ]
}
```

## Tile Definitions

### Tile 1: Live Telemetry (Time-series line chart)

```json
{
    "id": "tile_live_telemetry",
    "title": "Live Sensor Telemetry",
    "visualType": "line",
    "dataSourceId": "ds_eventhouse",
    "query": "SensorTelemetry\n| where Timestamp > ago(dynamic_timerange)\n| summarize AvgValue=avg(Value) by SensorId, bin(Timestamp, 1m)\n| order by Timestamp asc",
    "layout": { "x": 0, "y": 0, "width": 12, "height": 8 },
    "visualConfig": {
        "xColumn": "Timestamp",
        "yColumns": ["AvgValue"],
        "seriesColumn": "SensorId",
        "legend": { "visible": true, "position": "right" }
    }
}
```

### Tile 2: Equipment Health Scorecard (Multi-stat grid)

```json
{
    "id": "tile_equipment_health",
    "title": "Equipment Health Scorecard",
    "visualType": "multistat",
    "dataSourceId": "ds_eventhouse",
    "query": "EquipmentStatus\n| summarize arg_max(Timestamp, *) by EquipmentId\n| project EquipmentId, Status, LastUpdate=Timestamp\n| order by EquipmentId asc",
    "layout": { "x": 0, "y": 8, "width": 6, "height": 6 },
    "visualConfig": {
        "colorRules": [
            { "column": "Status", "value": "Operating", "color": "#4CAF50" },
            { "column": "Status", "value": "Fault", "color": "#F44336" },
            { "column": "Status", "value": "Maintenance", "color": "#FF9800" },
            { "column": "Status", "value": "Idle", "color": "#9E9E9E" }
        ]
    }
}
```

### Tile 3: Alert Timeline (Time-series bar chart)

```json
{
    "id": "tile_alert_timeline",
    "title": "Alert Timeline (24h)",
    "visualType": "bar",
    "dataSourceId": "ds_eventhouse",
    "query": "Alerts\n| where Timestamp > ago(24h)\n| project AlertId, EntityId, EntityType, Timestamp, Severity, Message, IsResolved\n| order by Timestamp desc",
    "layout": { "x": 6, "y": 8, "width": 6, "height": 6 },
    "visualConfig": {
        "xColumn": "Timestamp",
        "yColumns": ["AlertId"],
        "colorRules": [
            { "column": "Severity", "value": "Critical", "color": "#F44336" },
            { "column": "Severity", "value": "Warning", "color": "#FF9800" },
            { "column": "Severity", "value": "Info", "color": "#2196F3" }
        ]
    }
}
```

### Tile 4: OEE Benchmarking (Column chart with threshold)

```json
{
    "id": "tile_oee_benchmark",
    "title": "OEE by Production Line",
    "visualType": "column",
    "dataSourceId": "ds_eventhouse",
    "query": "ProductionMetrics\n| where Timestamp > ago(1h)\n| summarize AvgOEE=avg(OEE) by LineId\n| extend ThresholdOEE=0.75\n| order by LineId asc",
    "layout": { "x": 0, "y": 14, "width": 12, "height": 6 },
    "visualConfig": {
        "xColumn": "LineId",
        "yColumns": ["AvgOEE"],
        "referenceLine": { "value": 0.75, "label": "Target OEE (75%)", "color": "#FF5722" }
    }
}
```

## Template Variables

The deploy script resolves these variables at deploy time from `config.json`:

| Variable | Source | Example |
|----------|--------|---------|
| `{{kqlDatabaseId}}` | `config.kqlDatabase.id` | `8dbb2598-02d8-4fe6-84f0-7f16a05368ec` |
| `{{queryServiceUri}}` | `config.kqlDatabase.queryServiceUri` | `https://trd-avnf7am1q6yqb4mnwk.z2.kusto.fabric.microsoft.com` |
| `{{databaseName}}` | `config.kqlDatabase.name` | `SG_ManufacturingEventhouse` |

## Empty State Handling

Each tile query includes implicit empty-state handling via KQL Dashboard rendering:
- If a query returns 0 rows, the KQL Dashboard platform renders a "No data" placeholder
- For explicit empty-state messages, queries can use: `| union (print Message="No data for the selected period" | where 1==0)` pattern
