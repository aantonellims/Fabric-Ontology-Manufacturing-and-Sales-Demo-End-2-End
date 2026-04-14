# Feature Specification: Sales & Logistics Domain Extension

**Feature Branch**: `004-sales-domain-logistics`  
**Created**: 2026-04-12  
**Status**: Draft  
**Input**: Extend the Saint-Gobain Manufacturing Ontology demo with a Sales & Logistics domain to demonstrate cross-domain intelligence — traversing from manufacturing anomalies into sales/logistics to quantify business impact.

## User Scenarios & Testing *(mandatory)*

### User Story 1 — Sales Domain Ontology Extension (Priority: P1)

As a **demo presenter**, I want the ontology to include 5 new sales/logistics entity types (Customer, SalesOrder, SalesOrderLine, Shipment, Truck) with 6 relationships that bridge into the existing manufacturing domain, so that intelligent agents can traverse from a sensor anomaly through products, orders, and shipments to quantify business impact.

**Why this priority**: Without the ontology extension, no cross-domain traversal is possible. This is the foundational data model for all downstream capabilities.

**Independent Test**: Deploy the V2 ontology and query via GQL to confirm all 5 new entity types, their properties, and 6 relationships resolve correctly — including the bridge relationships (SalesOrderLine→Product and Shipment→Plant) that connect to existing manufacturing entities.

**Acceptance Scenarios**:

1. **Given** the existing manufacturing ontology is deployed and untouched, **When** the V2 ontology is deployed, **Then** it contains all existing entity types PLUS Customer, SalesOrder, SalesOrderLine, Shipment, and Truck with correct property schemas.
2. **Given** the V2 ontology is deployed, **When** a GQL query traverses from a SalesOrderLine to its Product to the Product's ProductionLine, **Then** the full cross-domain path resolves successfully.
3. **Given** the V2 ontology is deployed, **When** a GQL query traverses from a Shipment to its origin Plant, **Then** the relationship resolves to the correct existing Plant entity.
4. **Given** the V2 ontology is deployed, **When** the existing V1 ontology is queried, **Then** it returns the same results as before with no modifications.

---

### User Story 2 — Sample Data Generation & Lakehouse Ingestion (Priority: P1)

As a **demo presenter**, I want realistic sample sales/logistics data loaded into the Lakehouse (customers, trucks, orders, order lines, shipments) so that agents and dashboards have data to work with.

**Why this priority**: Ontology bindings require backing data. Without sample data, the entity types are empty shells.

**Independent Test**: Run the data ingestion script and confirm all 5 new tables exist in the Lakehouse with expected row counts and that foreign keys resolve correctly (e.g., every SalesOrderLine.ProductId matches an existing product).

**Acceptance Scenarios**:

1. **Given** the Lakehouse exists with existing manufacturing tables, **When** sample data ingestion runs, **Then** 5 new Delta tables are created (DIM_CUSTOMER, DIM_TRUCK, FACT_SALES_ORDER, FACT_SALES_ORDER_LINE, FACT_SHIPMENT) without modifying existing tables.
2. **Given** sample data is ingested, **When** DIM_CUSTOMER is queried, **Then** it contains ~8 European construction/automotive customers with valid segments and priorities.
3. **Given** sample data is ingested, **When** FACT_SALES_ORDER_LINE is joined to existing product data, **Then** every ProductId in order lines maps to a valid existing product.
4. **Given** sample data is ingested, **When** FACT_SHIPMENT is queried, **Then** every OriginPlantId maps to a valid existing plant, and every TruckId maps to a valid truck in DIM_TRUCK.

---

### User Story 3 — Truck Telemetry & GPS Simulator (Priority: P1)

As a **demo presenter**, I want a truck simulator that generates realistic GPS waypoints along 5 European routes between plants and customer cities, ingesting truck telemetry into KQL every 30 seconds, so that the live fleet map and agent responses reflect real-time truck positions.

**Why this priority**: Real-time truck movement is the visual centerpiece of the demo and feeds both the dashboard map and agent logistics analysis.

**Independent Test**: Start the simulator and confirm TruckTelemetry rows appear in KQL with valid GPS coordinates along the expected routes, at ~12 rows/minute for ~6 active trucks.

**Acceptance Scenarios**:

1. **Given** the TruckTelemetry KQL table is created, **When** the truck simulator runs for 2 minutes, **Then** ~24 telemetry rows are ingested with valid latitude/longitude pairs along one of the 5 defined European routes.
2. **Given** the simulator is running, **When** truck positions are queried in KQL, **Then** each truck's successive positions form a plausible path between its route origin and destination (coordinates progress along the route, not jumping randomly).
3. **Given** the simulator is running with 6 active trucks, **When** all truck statuses are queried, **Then** trucks have status values from the allowed set (InTransit, Loading, Delivered, Delayed, Recalled).
4. **Given** the existing sensor telemetry simulator from feature 003 is running, **When** the truck simulator is also started, **Then** both operate concurrently without interference.

---

### User Story 4 — V2 Ontology Deployment (Priority: P1)

As a **deployment operator**, I want a script that copies the existing ontology and adds the 5 sales entity types, 6 relationships, bindings, and contextualizations as a new V2 ontology, so that the original ontology remains untouched.

**Why this priority**: The V2 ontology is the prerequisite for the V2 Data Agent. Without it, no cross-domain queries work.

**Independent Test**: Run the deployment script, confirm the V2 ontology exists as a separate Fabric item, and confirm the V1 ontology is byte-for-byte identical to its pre-deployment state.

**Acceptance Scenarios**:

1. **Given** the existing ontology (SG_ManufacturingOntology) is deployed, **When** the V2 ontology deployment script runs, **Then** a new ontology item (SG_ManufacturingOntology_V2) is created containing all existing entities PLUS the 5 new sales/logistics entities.
2. **Given** the V2 ontology is deployed, **When** the original V1 ontology is inspected, **Then** it has zero changes — same entity types, relationships, and bindings as before.
3. **Given** the V2 ontology is deployed, **When** bindings are inspected, **Then** each new entity type has a NonTimeSeries binding to its corresponding Lakehouse table, and Truck has an additional TimeSeries binding to TruckTelemetry in KQL.

---

### User Story 5 — Data Agent V2 Deployment (Priority: P1)

As a **deployment operator**, I want a V2 Data Agent pointing to the V2 ontology, so that Foundry Agent V2 can issue cross-domain GQL queries spanning manufacturing and sales entities.

**Why this priority**: The Data Agent is the query interface for the Foundry Agent. Without it, the agent cannot access sales/logistics data from the ontology.

**Independent Test**: Deploy Data Agent V2, issue a GQL query that starts at a sensor and traverses through ProductionLine→Product→SalesOrderLine→SalesOrder→Customer, and confirm the full path returns data.

**Acceptance Scenarios**:

1. **Given** the V2 ontology and sample data are deployed, **When** Data Agent V2 is deployed, **Then** it is configured to use SG_ManufacturingOntology_V2.
2. **Given** Data Agent V2 is deployed, **When** a GQL query requests Products with their related SalesOrderLines and Customers, **Then** the cross-domain join returns correct results.
3. **Given** Data Agent V2 is deployed, **When** the existing V1 Data Agent is queried, **Then** it continues to work exactly as before with no changes.

---

### User Story 6 — Foundry Agent V2 Deployment (Priority: P1)

As a **demo presenter**, I want a V2 Foundry Agent with extended instructions and 2 new knowledge base articles (KB-009: Supply Chain Impact Assessment, KB-010: Customer Escalation Procedures), so that when an anomaly triggers, the agent's response includes sections on manufacturing impact, business impact (revenue at risk), customer impact, and logistics impact (affected trucks/shipments).

**Why this priority**: The agent's cross-domain response is the core value proposition — demonstrating that ontology traversal translates manufacturing events into business intelligence.

**Independent Test**: Send a test anomaly payload to Foundry Agent V2 and confirm the response contains distinct sections for Manufacturing, Business Impact, Customer Impact, and Logistics Impact with specific revenue figures and customer names.

**Acceptance Scenarios**:

1. **Given** the V2 ontology, Data Agent V2, and sample data are deployed, **When** Foundry Agent V2 receives a temperature anomaly alert for a sensor at the Aachen plant, **Then** the response includes a "Business Impact" section quantifying revenue at risk in euros.
2. **Given** Foundry Agent V2 receives an anomaly, **When** the affected production line produces products linked to active orders, **Then** the response lists specific affected customers by name and their order values.
3. **Given** Foundry Agent V2 receives an anomaly, **When** there are active shipments from the affected plant, **Then** the response identifies specific trucks and shipments with recommended actions (recall, reroute, hold).
4. **Given** Foundry Agent V2 is deployed, **When** the existing V1 Foundry Agent receives the same anomaly, **Then** it produces its original manufacturing-only response with no changes.

---

### User Story 7 — RTI Dashboard V2 with Live Fleet Map (Priority: P2)

As a **demo viewer**, I want a V2 real-time dashboard that includes the existing panels plus a new Live Fleet Map panel showing truck positions on a map colored by status, so that the audience can see trucks moving across Europe and watch them change status when anomalies occur.

**Why this priority**: The map visual is the "killer moment" of the demo but requires the P1 infrastructure (truck simulator, KQL table) to be in place first.

**Independent Test**: Open Dashboard V2 while the truck simulator is running and confirm truck dots appear on the map at correct geographic positions, colored by status, refreshing every 30 seconds.

**Acceptance Scenarios**:

1. **Given** the truck simulator is running, **When** Dashboard V2 is opened, **Then** Panel 5 (Live Fleet Map) shows truck dots at positions matching the latest KQL telemetry data.
2. **Given** Dashboard V2 is displayed, **When** 30 seconds elapse, **Then** truck positions update to reflect new telemetry data without manual refresh.
3. **Given** a truck has status "InTransit", **When** it is displayed on the map, **Then** its dot is green. "Loading" is blue. "Delayed" or "Recalled" is red.
4. **Given** the existing Dashboard V1 (SG-Dashboard-RTI) is opened, **Then** it displays exactly as before with no modifications.

---

### User Story 8 — Semantic Model V2 with Sales Tables & Measures (Priority: P2)

As a **demo presenter**, I want a V2 semantic model that includes all existing manufacturing tables plus the 5 new sales/logistics tables with relationships and DAX measures (Revenue at Risk, Customers Impacted, Orders Delayed, Active Shipments, Fleet Utilization %), so that demo dashboards and ad-hoc analysis can surface cross-domain KPIs.

**Why this priority**: The semantic model powers Power BI reports and dashboard visuals, but the core demo narrative works via the agent response even without it.

**Independent Test**: Deploy the V2 semantic model and confirm DAX queries against all new measures return non-zero values when sample data and active orders exist.

**Acceptance Scenarios**:

1. **Given** sample data is loaded, **When** the V2 semantic model is deployed, **Then** it contains all existing tables and relationships PLUS DIM_CUSTOMER, DIM_TRUCK, FACT_SALES_ORDER, FACT_SALES_ORDER_LINE, FACT_SHIPMENT with correct relationships.
2. **Given** the V2 semantic model is deployed, **When** "Revenue at Risk" measure is evaluated for an affected plant, **Then** it returns the sum of order line values for orders linked to products from that plant's production lines.
3. **Given** the V2 semantic model is deployed, **When** the existing V1 semantic model is queried, **Then** it returns identical results as before.

---

### User Story 9 — Power Automate Flow 2 for V2 Agent Routing (Priority: P2)

As a **system integrator**, I want a second Power Automate flow that routes anomaly alerts from Fabric Activator to the V2 Foundry Agent in parallel with the existing V1 flow, so that both agents process the same anomaly simultaneously without interfering with each other.

**Why this priority**: Enables the side-by-side comparison narrative (V1 = manufacturing only, V2 = manufacturing + business impact) but requires both agents to be deployed first.

**Independent Test**: Trigger a test anomaly and confirm both Foundry Agent V1 and V2 receive the alert and produce their respective responses independently.

**Acceptance Scenarios**:

1. **Given** both Power Automate flows are active, **When** an anomaly alert fires, **Then** both V1 and V2 Foundry Agents receive the payload within 5 seconds of each other.
2. **Given** Flow 2 routes to V2, **When** Flow 1 is inspected, **Then** Flow 1 has zero modifications and continues routing to V1 only.

---

### User Story 10 — Truck Status Changes on Anomaly (Priority: P3)

As a **demo viewer**, I want trucks carrying cargo from an affected production batch to automatically change status to "Delayed" or "Recalled" when an anomaly is detected, visible in real-time on the fleet map, so that the audience sees the immediate logistics cascade of a manufacturing event.

**Why this priority**: This is the most dramatic visual payoff but requires end-to-end pipeline integration (anomaly → agent → status update → map refresh).

**Independent Test**: Trigger a temperature anomaly for a plant, confirm the truck carrying affected products changes status in KQL within 60 seconds, and confirm the map dot changes from green to red.

**Acceptance Scenarios**:

1. **Given** TRK-003 is in transit carrying products from the Aachen plant's Float Line 1, **When** a temperature anomaly is detected on that line, **Then** TRK-003's status in TruckTelemetry changes to "Recalled" within 60 seconds.
2. **Given** a truck's status changes to "Recalled", **When** the dashboard map refreshes, **Then** that truck's dot changes from green to red.

---

### User Story 11 — End-to-End Demo Validation (Priority: P3)

As a **demo presenter**, I want to run a single validation script that confirms the entire cross-domain pipeline works hands-free: anomaly injection → Operations Agent → both Foundry Agents respond → dashboard updates → truck status changes on map.

**Why this priority**: Ensures demo reliability but depends on all other stories being complete.

**Independent Test**: Run the E2E validation script and confirm all pipeline stages complete within 90 seconds with no manual intervention.

**Acceptance Scenarios**:

1. **Given** all V2 components are deployed and simulators are running, **When** the E2E validation script injects a temperature anomaly, **Then** within 90 seconds: V1 agent produces a manufacturing response, V2 agent produces a cross-domain response with revenue figures, and at least one truck status changes on the fleet map.

---

### Edge Cases

- What happens when an anomaly affects a plant with no active shipments? → Agent should report "No active shipments from this plant" in the Logistics Impact section.
- What happens when a truck completes its route during an anomaly? → Truck at "Delivered" status should not be recalled; only "InTransit" or "Loading" trucks are candidates.
- What happens when multiple anomalies fire simultaneously for different plants? → Each anomaly should be processed independently; revenue at risk should not double-count shared orders.
- What happens when the truck simulator starts before TruckTelemetry KQL table exists? → Simulator should fail with a clear error message, not silently drop data.
- What happens when a SalesOrderLine references a product that has been removed from the ontology? → Graceful handling; agent should note "product data unavailable" rather than failing entirely.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: System MUST deploy a V2 ontology (SG_ManufacturingOntology_V2) containing all existing manufacturing entities plus 5 new entity types (Customer, SalesOrder, SalesOrderLine, Shipment, Truck) without modifying the V1 ontology.
- **FR-002**: System MUST establish 6 new relationships in the V2 ontology, including 2 bridge relationships that connect the sales domain to the existing manufacturing domain (SalesOrderLine→Product, Shipment→Plant).
- **FR-003**: System MUST ingest sample data into 5 new Lakehouse Delta tables (DIM_CUSTOMER, DIM_TRUCK, FACT_SALES_ORDER, FACT_SALES_ORDER_LINE, FACT_SHIPMENT) with referential integrity to existing product/plant data.
- **FR-004**: System MUST create a TruckTelemetry KQL table and a truck GPS simulator that generates ~12 telemetry rows per minute for ~6 trucks along 5 defined European routes.
- **FR-005**: System MUST deploy a V2 Data Agent (SG_ManufacturingAgent_V2) pointing to the V2 ontology that supports cross-domain GQL queries spanning manufacturing and sales entities.
- **FR-006**: System MUST deploy a V2 Foundry Agent (SG-FoundryAgent-V2) with extended instructions and knowledge base articles that produces business impact analysis (revenue at risk, affected customers, affected shipments) in response to manufacturing anomalies.
- **FR-007**: System MUST deploy a V2 semantic model (SG-Manufacturing-V2) containing all existing tables plus 5 new sales/logistics tables with cross-domain relationships and DAX measures.
- **FR-008**: System MUST deploy a V2 RTI dashboard (SG-Dashboard-RTI-V2) with a Live Fleet Map panel that displays truck positions from KQL, colored by status, refreshing every 30 seconds.
- **FR-009**: System MUST create a second Power Automate flow that routes anomaly alerts to the V2 Foundry Agent in parallel with the existing V1 flow.
- **FR-010**: All existing deployed artifacts (SG_ManufacturingOntology, SG_ManufacturingAgent, SG-FoundryAgent, SG-OperationsAgent, SG-Manufacturing semantic model, SG-Dashboard-RTI) MUST remain completely untouched throughout deployment.
- **FR-011**: Truck simulator MUST interpolate GPS positions between waypoints based on elapsed time and speed, producing coordinates that follow plausible road paths.
- **FR-012**: Foundry Agent V2 response MUST include distinct sections: Manufacturing Impact, Business Impact (with € revenue figures), Customer Impact (with customer names and order details), Logistics Impact (with truck IDs and recommended actions).
- **FR-013**: The truck simulator MUST operate concurrently with the existing sensor telemetry simulator without interference.
- **FR-014**: When an anomaly affects a production line, trucks carrying products from that line SHOULD change status to "Delayed" or "Recalled" within 60 seconds (P3).

### Key Entities

- **Customer**: A business that purchases Saint-Gobain products. Key attributes: unique identifier, name, region, country, market segment (Construction/Automotive/Industrial/Retail), annual revenue, priority tier (Platinum/Gold/Silver), contact information.
- **SalesOrder**: A confirmed purchase order from a customer. Key attributes: unique identifier, linked customer, order/due dates, status lifecycle (Confirmed→Shipped→Delivered or Cancelled), total value, priority.
- **SalesOrderLine**: An individual line item within a sales order specifying a product and quantity. Key attributes: unique identifier, linked order, linked product (bridge to manufacturing domain), quantity, pricing. This entity is the critical bridge between sales and manufacturing.
- **Shipment**: A physical delivery of goods from a plant to a customer destination. Key attributes: unique identifier, linked order, assigned truck, origin plant (link to existing Plant entity), destination, dates, status lifecycle (Loading→InTransit→Delivered or Delayed/Recalled), tracking number.
- **Truck**: A delivery vehicle with real-time GPS tracking. Key attributes: unique identifier, plate number, carrier, capacity, current status. Also has a time-series dimension with GPS coordinates, speed, heading, and ETA updated every 30 seconds.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A GQL query submitted to Data Agent V2 that starts at any sensor and traverses through ProductionLine → Product → SalesOrderLine → SalesOrder → Customer returns valid results within 5 seconds, demonstrating complete cross-domain connectivity.
- **SC-002**: When a manufacturing anomaly fires, Foundry Agent V2 responds within 30 seconds with a structured response containing revenue-at-risk figures in euros, at least one named customer, and at least one truck ID.
- **SC-003**: The Live Fleet Map on Dashboard V2 displays at least 5 truck positions simultaneously, with positions updating visibly every 30 seconds, and truck dots correctly colored by their current status.
- **SC-004**: All 6 existing deployed artifacts remain fully functional and unmodified after V2 deployment — verifiable by running existing validation scripts with identical results before and after.
- **SC-005**: The truck simulator sustains continuous operation for at least 1 hour, generating ~720 telemetry rows without errors or data gaps.
- **SC-006**: The E2E demo cycle (anomaly → agent response → truck status change → map update) completes within 90 seconds without manual intervention (P3).
- **SC-007**: At least 40 sales order lines successfully bridge to existing manufacturing products, confirming cross-domain referential integrity across the full sample dataset.

## Assumptions

- The existing V1 components (features 001–003) are fully deployed and operational before V2 deployment begins.
- The Fabric workspace has sufficient capacity to host V2 copies of the ontology, data agent, foundry agent, semantic model, and dashboard alongside existing V1 items.
- The existing 5 plant locations (Aachen, Herzogenrath, Chemillé, Serémange, Aniche) are used as truck route origins; no new plants are added.
- The sample products from the existing dataset are used as the product references in sales order lines — no new products are created.
- The truck simulator uses simplified straight-line interpolation between waypoints (not actual road routing), which is sufficient for demo purposes.
- European route distances and driving times are approximated; exact GPS coordinates follow major highway corridors but are not turn-by-turn accurate.
- ~8 customers are sufficient for the demo narrative; they represent recognizable European companies in construction/automotive segments.
- Power Automate flow creation is a manual configuration step (documented in quickstart) rather than a scripted deployment, consistent with feature 002's approach.
- DefaultAzureCredential is the sole authentication mechanism for all deployment scripts, consistent with existing features.
- The KQL Eventhouse has capacity for the additional TruckTelemetry table alongside existing sensor telemetry tables.
