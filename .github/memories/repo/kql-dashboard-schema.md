# KQL Dashboard (Real-Time Dashboard) Definition Schema

## Schema Version
- Fabric Real-Time Dashboards use the **Azure Data Explorer dashboard schema v52**
- Schema URL: `https://dataexplorer.azure.com/static/d/schema/52/dashboard.json`
- Sub-schemas: `tile.json`, `query.json` at same base URL

## Critical: Tiles Do NOT Contain Inline Queries
In v52, tiles reference queries via `queryRef`, NOT inline `query`/`dataSourceId`:

```json
// WRONG (causes "must have required property 'queryRef'" error)
{ "id": "...", "query": "KQL text", "dataSourceId": "..." }

// CORRECT
{ "id": "...", "queryRef": { "kind": "query", "queryId": "<query-uuid>" } }
```

## Queries Are a Separate Top-Level Array
```json
"queries": [
  {
    "id": "<uuid>",
    "dataSource": { "kind": "inline", "dataSourceId": "<datasource-uuid>" },
    "text": "KQL query text",
    "usedVariables": ["_startTime", "_endTime"]
  }
]
```

## visualOptions Use Primitives, NOT Objects
```json
// WRONG (causes "must be string,null" / "must be array,null")
"xColumn": { "type": "infer" },
"yColumns": { "type": "infer" }

// CORRECT
"xColumn": null,
"yColumns": null,
"seriesColumns": null,
"yAxisMinimumValue": null,
"yAxisMaximumValue": null
```

## multipleYAxes Requires showMultiplePanels
```json
"multipleYAxes": {
  "base": { "id": "-1", "columns": [], "label": "", ... },
  "additional": [],
  "showMultiplePanels": false   // <-- REQUIRED in v52
}
```

## Required Top-Level Properties
- `$schema`, `schema_version: "52"`, `id`, `title`
- `dataSources[]`: `{id, name, scopeId: "kusto", kind: "manual-kusto", clusterUri, database}`
- `pages[]`: `{id, name}` (min 1)
- `parameters[]`, `queries[]`, `tiles[]`, `baseQueries[]`
- `autoRefresh: {enabled, defaultInterval?, minInterval?}`
