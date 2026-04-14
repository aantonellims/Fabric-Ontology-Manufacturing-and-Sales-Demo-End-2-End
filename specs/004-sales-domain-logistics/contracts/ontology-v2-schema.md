# Contract: V2 Ontology Entity & Relationship JSON Schemas

**Feature**: 004-sales-domain-logistics

## Entity Type JSON Schema

Each entity type definition follows the existing pattern in `ontology/entity-types/`. Example for Customer:

```json
{
  "id": "customer",
  "displayName": "Customer",
  "description": "A business that purchases Saint-Gobain products",
  "properties": [
    { "id": "CustomerId", "displayName": "Customer ID", "type": "String", "isKey": true },
    { "id": "Name", "displayName": "Name", "type": "String" },
    { "id": "Region", "displayName": "Region", "type": "String" },
    { "id": "Country", "displayName": "Country", "type": "String" },
    { "id": "Segment", "displayName": "Segment", "type": "String" },
    { "id": "AnnualRevenue", "displayName": "Annual Revenue", "type": "Double" },
    { "id": "PriorityTier", "displayName": "Priority Tier", "type": "String" },
    { "id": "ContactEmail", "displayName": "Contact Email", "type": "String" },
    { "id": "ContactPhone", "displayName": "Contact Phone", "type": "String" }
  ]
}
```

## Relationship JSON Schema

```json
{
  "id": "places",
  "displayName": "Places",
  "description": "Customer places SalesOrder",
  "fromEntityType": "customer",
  "toEntityType": "salesOrder",
  "cardinality": "OneToMany"
}
```

## Bridge Relationships (Cross-Domain)

- `for-product.json`: `fromEntityType: "salesOrderLine"`, `toEntityType: "product"` (existing V1 entity)
- `departs-from.json`: `fromEntityType: "shipment"`, `toEntityType: "plant"` (existing V1 entity)

## NonTimeSeries Binding Schema

```json
{
  "entityTypeId": "customer",
  "bindingType": "NonTimeSeries",
  "dataSource": {
    "type": "Lakehouse",
    "lakehouseId": "<from config.lakehouse.id>",
    "tableName": "DIM_CUSTOMER"
  },
  "propertyMappings": [
    { "propertyId": "CustomerId", "columnName": "CustomerId" },
    { "propertyId": "Name", "columnName": "Name" }
  ]
}
```

## TimeSeries Binding Schema (Truck)

```json
{
  "entityTypeId": "truck",
  "bindingType": "TimeSeries",
  "dataSource": {
    "type": "KQLDatabase",
    "kqlDatabaseId": "<from config.kqlDatabase.id>",
    "tableName": "TruckTelemetry"
  },
  "timestampColumn": "Timestamp",
  "entityIdColumn": "TruckId",
  "propertyMappings": [
    { "propertyId": "Latitude", "columnName": "Latitude" },
    { "propertyId": "Longitude", "columnName": "Longitude" },
    { "propertyId": "Speed", "columnName": "Speed" },
    { "propertyId": "Heading", "columnName": "Heading" },
    { "propertyId": "Status", "columnName": "Status" },
    { "propertyId": "ETA", "columnName": "ETA" }
  ]
}
```
