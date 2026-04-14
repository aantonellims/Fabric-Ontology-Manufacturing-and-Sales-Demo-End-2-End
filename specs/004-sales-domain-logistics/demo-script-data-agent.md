# Data Agent V2 — Demo Script
# 
# Scenario: Temperature anomaly detected at Saint-Gobain Aachen Flat Glass plant.
# Walk through the impact assessment using natural language queries.
#
# IMPORTANT: Open a FRESH Data Agent V2 chat for each demo run.
# Some queries work better when phrased to match GQL edge directions.

## ─── ACT 1: Situational Awareness ───────────────────────────

# 1. Set the stage — what plants do we have?
List all manufacturing plants with their name and country

# 2. What customers are we serving?
Show all customers sorted by priority tier, with their country and annual revenue

# 3. How many active orders and shipments?
How many sales orders do we have? Show a summary by status


## ─── ACT 2: Anomaly Hits Aachen ─────────────────────────────

# 4. An anomaly is detected — what ships from Aachen?
Find sales orders shipped via shipments that depart from Saint-Gobain Aachen Flat Glass. Return the shipment ID, destination city, and order total value

# 5. Which customers are affected?
Find customers who placed sales orders that have shipments departing from Saint-Gobain Aachen Flat Glass. Return the customer name, priority tier, order ID, and order total value

# 6. What products are in those orders?
Find sales orders shipped via shipments departing from Saint-Gobain Aachen Flat Glass. For those orders, show the product names, quantities, and line totals


## ─── ACT 3: Logistics Impact ────────────────────────────────

# 7. Which trucks are carrying Aachen shipments?
Find shipments that depart from Saint-Gobain Aachen Flat Glass and show which truck carries each one, with the truck carrier name and shipment status

# 8. Are any shipments already in transit?
Show all shipments with status InTransit, including origin plant name, destination city, truck ID, and carrier

# 9. What about the delayed shipment?
Which shipments are currently delayed? Show the shipment ID, destination, truck ID, and carrier name


## ─── ACT 4: Customer Deep Dives ─────────────────────────────

# 10. Focus on our top customer
What orders has Bouygues Construction placed? Show the order ID, status, total value, and priority

# 11. Trace Bouygues' full supply chain
What products does Bouygues Construction order? Show product names, quantities, and line totals

# 12. Bouygues shipment details
Find shipments for Bouygues Construction orders. Show shipment ID, destination, status, and truck carrier


## ─── ACT 5: Revenue at Risk Assessment ──────────────────────

# 13. The big question — total exposure
What is the total revenue at risk from sales orders shipping from Saint-Gobain Aachen Flat Glass? Show each affected customer, their priority tier, and order values

# 14. Full trace for the highest-value order
Trace order SG-SO-004: who is the customer, what products are ordered, which shipment carries it, what truck, and from which plant?

# 15. Platinum customer exposure
Show all Platinum-tier customers and their order details including status and total value


## ─── ACT 6: Fleet Overview ──────────────────────────────────

# 16. Fleet status check
List all trucks with their carrier, capacity, and home base city

# 17. Truck assignment overview  
Show each truck and what shipments it is carrying, with shipment status and destination

# 18. Which trucks serve Aachen?
Find trucks carrying shipments that depart from Saint-Gobain Aachen Flat Glass. Show truck ID, carrier, shipment ID, and shipment status


## ─── ACT 7: E2E Anomaly → Business Impact (THE WOW) ────────
#
# SETUP: Before this act, inject an anomaly:
#   python tests/inject_anomalies.py temperature
# This injects a 1250°C reading on sensor SG-SN-015 (Autoclave Temperature)
# at the Aachen plant. Normal threshold is 1100°C.
#
# The demo story: You receive a sensor alert. Using ONLY the Data Agent,
# you trace from the raw anomaly through the ontology to discover
# who is financially impacted.

# 19. STEP 1 — A sensor alarm fires. What is this sensor?
What is sensor SG-SN-015? Show its name, type, unit, and which equipment it belongs to

# 20. STEP 2 — Identify the equipment. Where is it?
What is equipment SG-EQ-008? Show its name, type, and which plant it is located in

# 21. STEP 3 — Now we know it's Aachen. Who ships from there?
Find customers who placed sales orders that have shipments departing from Saint-Gobain Aachen Flat Glass. Return the customer name, priority tier, order ID, and order total value

# 22. STEP 4 — What products are at risk in those orders?
Find sales orders shipped via shipments departing from Saint-Gobain Aachen Flat Glass. For those orders, show the product names, quantities, and line totals

# 23. STEP 5 — Are any trucks already on the road with affected goods?
Find trucks carrying shipments that depart from Saint-Gobain Aachen Flat Glass. Show truck ID, carrier, shipment ID, and shipment status

# 24. STEP 6 — Executive summary: from sensor to €
A temperature anomaly on sensor SG-SN-015 affects the Autoclave Unit at Saint-Gobain Aachen Flat Glass. Find all customers with sales orders shipping from that plant, show their priority tier, order values, and which trucks are carrying the shipments


## ─── TIPS ────────────────────────────────────────────────────
#
# If a query fails, rephrase to match the graph direction:
#   ✗ "shipments from Aachen" (agent starts from Plant, wrong direction)
#   ✓ "sales orders shipped via shipments departing from Aachen" (starts from Order)
#
# The graph edges flow:
#   Customer → SalesOrder → SalesOrderLine → Product
#   SalesOrder → Shipment → Plant (origin)
#   Shipment → Truck
#
# Reserved GQL words that need backtick escaping (handled by agent):
#   Product, Contains, For_Product, Departs_From, Carried_By, Shipped_Via
