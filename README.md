# Fuel Optimizer API

A Django REST API that calculates the optimal (cheapest) fuel stops for a truck route between two US locations.

## Features

- Takes a start and end location within the USA
- Returns the full route polyline
- Calculates fuel stops every 500 miles using cheapest stations along the route
- Picks the lowest-price station in each state crossed
- Returns total fuel cost based on 10 MPG vehicle

## Tech Stack

- Django 5.2 + Django REST Framework
- OpenRouteService API (geocoding + directions)
- SQLite database
- Fuel price data from provided CSV

---

## Setup & Installation

### 1. Clone the repo

```bash
git clone https://github.com/yourusername/fuel_optimizer.git
cd fuel_optimizer
```

### 2. Create and activate virtual environment

```bash
python -m venv venv

# Windows
venv\Scripts\activate

# Mac/Linux
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Set environment variables

Copy the example env file and fill in your values:

```bash
cp .env.example .env
```

Edit `.env`:

```
DJANGO_SECRET_KEY=your-secret-key-here
DJANGO_DEBUG=True
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1
ORS_API_KEY=your-openrouteservice-api-key-here
```

> Get a free ORS API key at https://openrouteservice.org/dev/#/signup

**Note:** For quick local testing you can also hardcode the key directly in `routing/services.py` line 6.

### 5. Run migrations

```bash
python manage.py migrate
```

### 6. Import fuel station data

```bash
python manage.py import_fuel fuel-prices-for-be-assessment.csv
```

### 7. Start the server

```bash
python manage.py runserver
```

---

## API Usage

### `POST /api/route/`

**Request:**

```json
{
    "start": "New York, NY",
    "end": "Los Angeles, CA"
}
```

**Response:**

```json
{
    "start": "New York, NY",
    "end": "Los Angeles, CA",
    "distance_miles": 2789.45,
    "route_polyline": "_p~iF~ps|U...",
    "total_fuel_cost_usd": 98.34,
    "fuel_stops": [
        {
            "stop_number": 1,
            "station_name": "LOVES TRAVEL STOP #123",
            "city": "Columbus",
            "state": "OH",
            "price_per_gallon": 3.007,
            "gallons_needed": 50.0,
            "cost_at_stop": 150.37,
            "miles_into_trip": 500.0,
            "lat": 39.96,
            "lon": -82.99
        }
    ]
}
```

### Testing with curl (Windows Git Bash)

```bash
curl -X POST http://127.0.0.1:8000/api/route/ \
  -H "Content-Type: application/json" \
  -d "{\"start\": \"New York, NY\", \"end\": \"Los Angeles, CA\"}"
```

### Testing with Postman

- Method: `POST`
- URL: `http://127.0.0.1:8000/api/route/`
- Headers: `Content-Type: application/json`
- Body → raw → JSON:

```json
{
    "start": "New York, NY",
    "end": "Los Angeles, CA"
}
```

---

## Project Structure

```
fuel_optimizer/
├── fuel_optimizer/
│   ├── settings.py       # Django settings (env-based secrets)
│   └── urls.py           # Root URL config
├── routing/
│   ├── models.py         # FuelStation model
│   ├── views.py          # RouteAPIView (POST handler)
│   ├── services.py       # ORS geocoding + directions (max 3 API calls)
│   ├── fuel_optimizer.py # Core algorithm: route decoding + cheapest stop logic
│   ├── urls.py           # /api/route/ endpoint
│   └── management/
│       └── commands/
│           └── import_fuel.py  # CSV import command
├── fuel-prices-for-be-assessment.csv
├── requirements.txt
├── .env.example
└── README.md
```

---

## How It Works

1. **Geocoding** — start and end locations are converted to coordinates via ORS Geocode API
2. **Routing** — a single ORS Directions API call returns the route geometry and total distance
3. **Fuel Planning** — the encoded polyline is decoded into GPS points; every 500 miles a stop is placed, the nearest US state is identified, and the cheapest fuel station in that state (from the CSV data) is selected
4. **Cost Calculation** — gallons = miles ÷ 10 MPG, cost = gallons × price per gallon

> Total ORS API calls: **3 max** (geocode start + geocode end + directions)

---

## License

MIT
