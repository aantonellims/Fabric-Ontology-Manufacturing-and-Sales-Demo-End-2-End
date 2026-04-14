# KB-009: Supply Chain Impact Assessment

## Revenue at Risk Calculation

Revenue at Risk = Sum of LineTotal for all SalesOrderLines where:
- ProductId matches a product from the affected production line
- Parent SalesOrder has Status IN (Confirmed, Shipped) — not Delivered or Cancelled

### GQL Query Pattern — Shipment-Based Plant Impact

Step 1: Find orders shipping from the affected plant
```gql
MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant)
WHERE p.Name = "<affected_plant>"
RETURN so.OrderId, so.TotalValue, sh.ShipmentId, sh.Status
```

Step 2: Find products + revenue in those orders
```gql
MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant),
      (so)-[:`Contains`]->(sol:SalesOrderLine)-[:`For_Product`]->(pr:`Product`)
WHERE p.Name = "<affected_plant>"
RETURN so.OrderId, pr.Name, sol.Quantity, sol.LineTotal, so.TotalValue
```

Step 3: Find affected customers with priority tiers
```gql
MATCH (c:Customer)-[:Places]->(so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant)
WHERE p.Name = "<affected_plant>"
RETURN c.Name, c.PriorityTier, so.OrderId, so.TotalValue
```

Step 4: Find trucks carrying affected shipments
```gql
MATCH (so:SalesOrder)-[:`Shipped_Via`]->(sh:Shipment)-[:`Departs_From`]->(p:Plant),
      (sh)-[:`Carried_By`]->(t:Truck)
WHERE p.Name = "<affected_plant>"
RETURN sh.ShipmentId, sh.Status, t.TruckId, t.Carrier
```

NOTE: Always use backtick escaping for `Product`, `Contains`, `For_Product`, `Departs_From`, `Carried_By`, `Shipped_Via` — these are GQL reserved words or contain underscores.

## Order Priority Classification

- **Critical**: DueDate within 48 hours AND customer is Platinum tier
- **High**: DueDate within 7 days OR customer is Platinum tier
- **Medium**: DueDate within 14 days
- **Low**: DueDate beyond 14 days

## Rescheduling Decision Matrix

| Order Priority | Anomaly Severity | Action |
|---------------|------------------|--------|
| Critical | Any | Immediate customer notification + source from alternate plant |
| High | Major | Customer notification within 4h + evaluate alternate sourcing |
| High | Minor | Monitor + prepare contingency plan |
| Medium | Major | Customer notification within 24h |
| Medium | Minor | No immediate action, monitor resolution |
| Low | Any | Adjust delivery schedule, no notification needed |

## Alternate Sourcing by Product Category

| Category | Primary Plant | Backup Plants |
|----------|--------------|---------------|
| Flat Glass | Aachen | Aniche |
| Float Glass | Aniche | Aachen |
| Insulation | Chemillé | (none — single source) |
| Mortars | Serémange | (none — single source) |
| Automotive Glass | Herzogenrath | (none — single source) |

## Impact Severity Thresholds

- **Revenue > €500K**: Executive notification required
- **Revenue > €100K**: Account manager escalation
- **Revenue > €10K**: Standard monitoring
- **Multiple Platinum customers**: Automatic VP escalation regardless of revenue
