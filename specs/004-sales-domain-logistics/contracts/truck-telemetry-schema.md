# Contract: TruckTelemetry KQL Table Schema

**Feature**: 004-sales-domain-logistics

## KQL Table Definition

```kql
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

## Column Descriptions

| Column | Type | Description | Range |
|--------|------|-------------|-------|
| Timestamp | datetime | UTC timestamp of telemetry reading | Current time |
| TruckId | string | FK → DIM_TRUCK.TruckId | `SG-TRK-001` through `SG-TRK-006` |
| Latitude | real | GPS latitude | 43.0–53.0 (Europe) |
| Longitude | real | GPS longitude | -2.0–13.0 (Europe) |
| Speed | real | Current speed in km/h | 0–120 (0 when Loading/Delivered) |
| Heading | real | Compass bearing in degrees | 0–360 |
| Status | string | Current truck status | InTransit, Loading, Delivered, Delayed, Recalled |
| ETA | datetime | Estimated time of arrival | Future datetime or null if Delivered |
| RouteId | string | Active route identifier | `ROUTE-001` through `ROUTE-005` |
| ShipmentId | string | Active shipment identifier | `SG-SH-NNN` |

## Ingestion Policy

```kql
.alter table TruckTelemetry policy streamingingestion enable
```

## Simulator Output Format

Each simulator cycle (every 30s) produces one row per active truck:

```json
{
    "Timestamp": "2026-04-12T14:30:00Z",
    "TruckId": "SG-TRK-001",
    "Latitude": 50.7753,
    "Longitude": 6.0839,
    "Speed": 82.5,
    "Heading": 245.3,
    "Status": "InTransit",
    "ETA": "2026-04-12T18:45:00Z",
    "RouteId": "ROUTE-001",
    "ShipmentId": "SG-SH-003"
}
```

## Route Definitions (truck_routes.json)

5 European routes between SG plant origins and customer destinations:

| RouteId | Origin (Plant) | Destination | Distance (km) | Est. Transit (h) |
|---------|---------------|-------------|----------------|-------------------|
| ROUTE-001 | Aachen, DE | Paris, FR | ~480 | ~6 |
| ROUTE-002 | Herzogenrath, DE | Amsterdam, NL | ~250 | ~3 |
| ROUTE-003 | Chemillé, FR | Brussels, BE | ~580 | ~7 |
| ROUTE-004 | Serémange, FR | Munich, DE | ~520 | ~6.5 |
| ROUTE-005 | Aniche, FR | Lyon, FR | ~650 | ~8 |

Each route has 8-12 waypoints with `{lat, lon, km_from_start}`:

```json
{
    "routeId": "ROUTE-001",
    "origin": { "name": "Aachen", "lat": 50.7753, "lon": 6.0839 },
    "destination": { "name": "Paris", "lat": 48.8566, "lon": 2.3522 },
    "distanceKm": 480,
    "estimatedHours": 6,
    "waypoints": [
        { "lat": 50.7753, "lon": 6.0839, "km": 0 },
        { "lat": 50.6833, "lon": 5.5667, "km": 45 },
        { "lat": 50.4501, "lon": 4.4820, "km": 130 },
        { "lat": 50.0875, "lon": 3.5208, "km": 220 },
        { "lat": 49.8448, "lon": 3.2877, "km": 280 },
        { "lat": 49.4432, "lon": 2.8231, "km": 350 },
        { "lat": 49.0097, "lon": 2.5479, "km": 420 },
        { "lat": 48.8566, "lon": 2.3522, "km": 480 }
    ]
}
```

## GPS Interpolation Algorithm

```
1. elapsed_time = now - shipment_start_time
2. km_traveled = elapsed_time_hours × avg_speed_kmh
3. Find waypoints[i] and waypoints[i+1] where waypoints[i].km <= km_traveled < waypoints[i+1].km
4. fraction = (km_traveled - waypoints[i].km) / (waypoints[i+1].km - waypoints[i].km)
5. lat = waypoints[i].lat + fraction × (waypoints[i+1].lat - waypoints[i].lat)
6. lon = waypoints[i].lon + fraction × (waypoints[i+1].lon - waypoints[i].lon)
7. heading = bearing(waypoints[i], waypoints[i+1])
8. speed = avg_speed × (0.9 + random() × 0.2)  # ±10% variance
```
