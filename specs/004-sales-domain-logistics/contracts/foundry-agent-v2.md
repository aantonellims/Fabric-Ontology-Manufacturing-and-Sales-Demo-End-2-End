# Contract: Foundry Agent V2 Instructions & KB Format

**Feature**: 004-sales-domain-logistics

## V2 System Prompt Structure

The V2 instructions extend V1 with additional analysis sections:

```markdown
# SG-FoundryAgent-V2 System Prompt

[... All V1 system prompt content copied verbatim ...]

## Extended Analysis: Sales & Business Impact

When you receive a manufacturing anomaly alert, after completing the standard 
manufacturing impact analysis, perform the following additional analysis using 
the V2 Data Agent's GQL capabilities:

### Business Impact Assessment

1. Identify the affected production line from the anomaly
2. Query: ProductionLine → Product (via Produces relationship)
3. For each affected product, query: Product → SalesOrderLine (via For_Product relationship)
4. Aggregate: Sum of LineTotal for all affected order lines = Revenue at Risk (€)
5. Query: SalesOrderLine → SalesOrder → Customer to identify affected customers

### Customer Impact Assessment

For each affected customer:
- Customer name and priority tier (Platinum/Gold/Silver)
- Total order value at risk
- Number of affected orders and due dates
- Recommended escalation level per KB-010

### Logistics Impact Assessment

1. Identify the affected plant from the production line
2. Query: Plant ← Shipment (via Departs_From relationship) where Status IN (InTransit, Loading)
3. For each active shipment, query: Shipment → Truck (via Carried_By relationship)
4. Report: Truck ID, current route, status, recommended action (Recall/Hold/Reroute/Continue)

### Response Format

Structure your response with these sections:

## Manufacturing Impact
[Standard V1 analysis: sensors, equipment, production line, recommended actions]

## Business Impact
- **Revenue at Risk**: €[amount]
- **Affected Products**: [list with quantities]
- **At-Risk Orders**: [table: OrderId | Customer | Value | DueDate | Status]

## Customer Impact
- [Customer Name] ([Tier]) — €[value] — [escalation recommendation]

## Logistics Impact
- **Active Shipments**: [count] from [plant]
- [ShipmentId] → [TruckId] ([Status]) — Action: [Recall/Hold/Continue]
```

## KB-009: Supply Chain Impact Assessment

```markdown
# KB-009: Supply Chain Impact Assessment

## Revenue at Risk Calculation

Revenue at Risk = Sum of LineTotal for all SalesOrderLines where:
- ProductId matches a product from the affected production line
- Parent SalesOrder has Status IN (Confirmed, Shipped) — not Delivered or Cancelled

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
```

## KB-010: Customer Escalation Procedures

```markdown
# KB-010: Customer Escalation Procedures

## Tier-Based Response SLAs

| Customer Tier | Notification Deadline | Escalation Level | Communication Channel |
|-------------|---------------------|-------------------|----------------------|
| Platinum | < 1 hour | VP-level | Phone + Email |
| Gold | < 4 hours | Manager-level | Email + Portal |
| Silver | < 24 hours | Standard | Email |

## Communication Template

Subject: [URGENT] Delivery Impact Notice — Order [OrderId]

Dear [Contact],

We are writing to inform you of a production event at our [Plant] facility 
that may affect your order [OrderId] for [Product] (Qty: [Quantity]).

**Current Status**: [Assessment]
**Estimated Impact**: [Timeline adjustment]
**Recommended Action**: [Specific next steps]

Our team is actively working to minimize any disruption. We will provide 
an update within [SLA timeframe].

## Escalation Matrix

1. First response: Automated email from agent
2. If Platinum + Critical: Immediate phone call from account manager
3. If unresolved > SLA: Escalate to regional director
4. If revenue > €100K at risk: Executive briefing
```
