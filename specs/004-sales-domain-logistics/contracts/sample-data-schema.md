# Contract: Sample Data CSV Schemas

**Feature**: 004-sales-domain-logistics

## DIM_CUSTOMER (customers.csv)

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| CustomerId | string | No | PK, format: `SG-CU-NNN` |
| Name | string | No | European company name |
| Region | string | No | Western Europe, Central Europe, Northern Europe |
| Country | string | No | ISO 2-letter: DE, FR, NL, BE, LU, CH |
| Segment | string | No | Construction, Automotive, Industrial, Retail |
| AnnualRevenue | double | No | EUR, range 5M–500M |
| PriorityTier | string | No | Platinum, Gold, Silver |
| ContactEmail | string | No | Valid email format |
| ContactPhone | string | Yes | European phone format |

**Expected rows**: ~8

## DIM_TRUCK (trucks.csv)

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| TruckId | string | No | PK, format: `SG-TRK-NNN` |
| PlateNumber | string | No | European plate format |
| Carrier | string | No | Logistics provider name |
| CapacityTons | double | No | Range 5–25 |
| CurrentStatus | string | No | Available, InTransit, Loading, Maintenance |
| HomeBaseCity | string | No | European city |

**Expected rows**: ~6

## FACT_SALES_ORDER (sales_orders.csv)

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| OrderId | string | No | PK, format: `SG-SO-NNN` |
| CustomerId | string | No | FK → DIM_CUSTOMER.CustomerId |
| OrderDate | datetime | No | ISO 8601, range: last 90 days |
| DueDate | datetime | No | ISO 8601, OrderDate + 7..30 days |
| Status | string | No | Confirmed, Shipped, Delivered, Delayed, Cancelled |
| TotalValue | double | No | EUR, computed from order lines |
| Priority | string | No | Standard, Expedited, Critical |
| Currency | string | No | Always `EUR` |

**Expected rows**: ~20

## FACT_SALES_ORDER_LINE (sales_order_lines.csv)

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| LineId | string | No | PK, format: `SG-SOL-NNN` |
| OrderId | string | No | FK → FACT_SALES_ORDER.OrderId |
| ProductId | string | No | FK → DIM_PRODUCT.ProductId (**existing table**) |
| Quantity | integer | No | Range 10–500 |
| UnitPrice | double | No | EUR, range 50–5000 |
| LineTotal | double | No | Quantity × UnitPrice |

**Expected rows**: ~40  
**Critical FK**: ProductId must exist in existing `products.csv`

## FACT_SHIPMENT (shipments.csv)

| Column | Type | Nullable | Constraints |
|--------|------|----------|-------------|
| ShipmentId | string | No | PK, format: `SG-SH-NNN` |
| OrderId | string | No | FK → FACT_SALES_ORDER.OrderId |
| TruckId | string | No | FK → DIM_TRUCK.TruckId |
| OriginPlantId | string | No | FK → DIM_PLANT.PlantId (**existing table**) |
| DestinationCity | string | No | European city |
| DestinationCountry | string | No | ISO 2-letter |
| ShipDate | datetime | No | ISO 8601 |
| EstDeliveryDate | datetime | No | ISO 8601, ShipDate + 1..5 days |
| Status | string | No | Loading, InTransit, Delivered, Delayed, Recalled |
| TrackingNumber | string | No | Format: `TRK-XXXXXXXXXX` |

**Expected rows**: ~15  
**Critical FKs**: OriginPlantId must exist in existing `plants.csv`, TruckId must exist in `trucks.csv`

## Referential Integrity Rules

All of these must pass before ontology deployment:

1. `FACT_SALES_ORDER.CustomerId` ⊆ `DIM_CUSTOMER.CustomerId`
2. `FACT_SALES_ORDER_LINE.OrderId` ⊆ `FACT_SALES_ORDER.OrderId`
3. `FACT_SALES_ORDER_LINE.ProductId` ⊆ `DIM_PRODUCT.ProductId` (existing)
4. `FACT_SHIPMENT.OrderId` ⊆ `FACT_SALES_ORDER.OrderId`
5. `FACT_SHIPMENT.TruckId` ⊆ `DIM_TRUCK.TruckId`
6. `FACT_SHIPMENT.OriginPlantId` ⊆ `DIM_PLANT.PlantId` (existing)
