# Data Model: Sales & Logistics Domain Extension

**Feature**: 004-sales-domain-logistics | **Date**: 2026-04-12

## Entity Types

### Existing (copied to V2 — no modifications)

| Entity | Table | Binding | Status |
|--------|-------|---------|--------|
| Plant | DIM_PLANT | NonTimeSeries | Copied as-is |
| ProductionLine | DIM_LINE | NonTimeSeries | Copied as-is |
| Equipment | DIM_EQUIPMENT | NonTimeSeries + TimeSeries | Copied as-is |
| Sensor | DIM_SENSOR | NonTimeSeries + TimeSeries | Copied as-is |
| Product | DIM_PRODUCT | NonTimeSeries | Copied as-is |
| WorkOrder | DIM_WORKORDER | NonTimeSeries | Copied as-is |

### New — Sales & Logistics Domain

#### Customer

| Property | Type | Required | Description |
|----------|------|----------|-------------|
| CustomerId | String | Yes | Primary key (e.g., `SG-CU-001`) |
| Name | String | Yes | Company name |
| Region | String | Yes | Geographic region (Western Europe, Central Europe, etc.) |
| Country | String | Yes | ISO country (DE, FR, NL, BE, etc.) |
| Segment | String | Yes | Market segment: Construction, Automotive, Industrial, Retail |
| AnnualRevenue | Double | Yes | Annual revenue in EUR |
| PriorityTier | String | Yes | Platinum, Gold, Silver |
| ContactEmail | String | Yes | Primary contact email |
| ContactPhone | String | No | Phone number |

**Binding**: NonTimeSeries → Lakehouse `DIM_CUSTOMER` (CustomerId as key)

#### SalesOrder

| Property | Type | Required | Description |
|----------|------|----------|-------------|
| OrderId | String | Yes | Primary key (e.g., `SG-SO-001`) |
| CustomerId | String | Yes | FK → Customer |
| OrderDate | DateTime | Yes | Order placed date |
| DueDate | DateTime | Yes | Expected delivery date |
| Status | String | Yes | Confirmed, Shipped, Delivered, Delayed, Cancelled |
| TotalValue | Double | Yes | Total order value in EUR |
| Priority | String | Yes | Standard, Expedited, Critical |
| Currency | String | Yes | Always EUR |

**Binding**: NonTimeSeries → Lakehouse `FACT_SALES_ORDER` (OrderId as key)

#### SalesOrderLine

| Property | Type | Required | Description |
|----------|------|----------|-------------|
| LineId | String | Yes | Primary key (e.g., `SG-SOL-001`) |
| OrderId | String | Yes | FK → SalesOrder |
| ProductId | String | Yes | FK → Product (**BRIDGE** to manufacturing domain) |
| Quantity | Integer | Yes | Ordered quantity |
| UnitPrice | Double | Yes | Price per unit in EUR |
| LineTotal | Double | Yes | Quantity × UnitPrice |

**Binding**: NonTimeSeries → Lakehouse `FACT_SALES_ORDER_LINE` (LineId as key)

#### Shipment

| Property | Type | Required | Description |
|----------|------|----------|-------------|
| ShipmentId | String | Yes | Primary key (e.g., `SG-SH-001`) |
| OrderId | String | Yes | FK → SalesOrder |
| TruckId | String | Yes | FK → Truck |
| OriginPlantId | String | Yes | FK → Plant (**BRIDGE** to manufacturing domain) |
| DestinationCity | String | Yes | Delivery city |
| DestinationCountry | String | Yes | Delivery country |
| ShipDate | DateTime | Yes | Shipment departure date |
| EstDeliveryDate | DateTime | Yes | Estimated arrival |
| Status | String | Yes | Loading, InTransit, Delivered, Delayed, Recalled |
| TrackingNumber | String | Yes | Tracking reference |

**Binding**: NonTimeSeries → Lakehouse `FACT_SHIPMENT` (ShipmentId as key)

#### Truck

| Property | Type | Required | Description |
|----------|------|----------|-------------|
| TruckId | String | Yes | Primary key (e.g., `SG-TRK-001`) |
| PlateNumber | String | Yes | License plate |
| Carrier | String | Yes | Logistics provider name |
| CapacityTons | Double | Yes | Max load capacity in metric tons |
| CurrentStatus | String | Yes | Available, InTransit, Loading, Maintenance |
| HomeBaseCity | String | Yes | Home depot city |

**Binding**: NonTimeSeries → Lakehouse `DIM_TRUCK` (TruckId as key)

**TimeSeries Binding** → KQL `TruckTelemetry`:

| TS Property | KQL Column | Type | Description |
|-------------|------------|------|-------------|
| Latitude | Latitude | real | GPS latitude |
| Longitude | Longitude | real | GPS longitude |
| Speed | Speed | real | Current speed km/h |
| Heading | Heading | real | Compass bearing (0-360) |
| Status | Status | string | InTransit, Loading, Delivered, Delayed, Recalled |
| ETA | ETA | datetime | Estimated time of arrival |

---

## Relationships

### Existing (copied to V2 — no modifications)

| Relationship | From → To | Cardinality |
|-------------|-----------|-------------|
| Has_Line | Plant → ProductionLine | 1:N |
| Has_Equipment | ProductionLine → Equipment | 1:N |
| Has_Sensor | Equipment → Sensor | 1:N |
| Produces | ProductionLine → Product | 1:N |
| Assigned_To | WorkOrder → ProductionLine | N:1 |

### New — Sales & Logistics Relationships

| Relationship | From → To | Cardinality | FK Field | Contextualization |
|-------------|-----------|-------------|----------|-------------------|
| Places | Customer → SalesOrder | 1:N | SalesOrder.CustomerId → Customer.CustomerId | Customer places SalesOrder |
| Contains | SalesOrder → SalesOrderLine | 1:N | SalesOrderLine.OrderId → SalesOrder.OrderId | SalesOrder contains SalesOrderLine |
| For_Product | SalesOrderLine → Product | N:1 | SalesOrderLine.ProductId → Product.ProductId | SalesOrderLine is for Product (**BRIDGE**) |
| Shipped_Via | SalesOrder → Shipment | 1:N | Shipment.OrderId → SalesOrder.OrderId | SalesOrder shipped via Shipment |
| Departs_From | Shipment → Plant | N:1 | Shipment.OriginPlantId → Plant.PlantId | Shipment departs from Plant (**BRIDGE**) |
| Carried_By | Shipment → Truck | N:1 | Shipment.TruckId → Truck.TruckId | Shipment carried by Truck |

---

## Cross-Domain Traversal Paths

The bridge relationships enable these GQL traversal paths:

1. **Anomaly → Revenue Impact**: Sensor → Equipment → ProductionLine → Product → SalesOrderLine → SalesOrder → Customer
2. **Plant → Logistics**: Plant ← Shipment → Truck (with TruckTelemetry time-series)
3. **Product → Customer**: Product ← SalesOrderLine → SalesOrder → Customer
4. **Equipment fault → Delivery impact**: Equipment → ProductionLine → Product → SalesOrderLine → SalesOrder → Shipment → Truck

---

## KQL Table: TruckTelemetry

```
.create table TruckTelemetry (
    Timestamp: datetime,
    TruckId: string,
    Latitude: real,
    Longitude: real,
    Speed: real,
    Heading: real,
    Status: string,
    ETA: datetime,
    RouteId: string,
    ShipmentId: string
)
```

**Ingestion**: Streaming ingest from truck simulator every 30 seconds  
**Retention**: Default (hot cache for real-time dashboard)

---

## Sample Data Summary

| Table | Rows | Key FKs |
|-------|------|---------|
| DIM_CUSTOMER | ~8 | — |
| DIM_TRUCK | ~6 | — |
| FACT_SALES_ORDER | ~20 | CustomerId → DIM_CUSTOMER |
| FACT_SALES_ORDER_LINE | ~40 | OrderId → FACT_SALES_ORDER, ProductId → DIM_PRODUCT (existing) |
| FACT_SHIPMENT | ~15 | OrderId → FACT_SALES_ORDER, TruckId → DIM_TRUCK, OriginPlantId → DIM_PLANT (existing) |
| TruckTelemetry (KQL) | Streaming | TruckId → DIM_TRUCK |
