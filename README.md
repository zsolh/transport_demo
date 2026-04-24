# Transport Demo

A simplified browser-based transportation exchange app inspired by freight-board tools such as SelexSped. It lets users post cargo, publish available trucks, search boards, and see suggested matches.

## Features

- Mobile-friendly dashboard, cargo board, truck board, and match board
- Dispatcher console for changing order status and ETA from a phone
- Client portal for shipment tracking by customer
- Manager report with live polling for recent order changes and order health
- Transport order file with change history and manual update workflow
- Admin console for creating, editing, deleting, and resetting demo data
- Cargo posting form with lane, weight, volume, date, and price
- Truck posting form with vehicle type, lane, capacity, date, and contact
- Simple matching score based on origin, destination, capacity, and date
- SQLite demo database by default
- Render web service configuration in `render.yaml`

## Main Screens

- `/operations` - searchable order board
- `/dispatcher` - dispatcher workspace with quick status updates
- `/client` - client shipment portal
- `/manager` - live manager report
- `/admin` - admin console for manipulating demo data
- `/cargo` and `/trucks` - freight exchange demo boards

## Run Locally

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000`.

## Deploy To Render

1. Push this `transport_demo` folder to a Git repository.
2. In Render, create a new Blueprint or Web Service from the repository.
3. Render will use `render.yaml`.
4. The service starts with:

```bash
gunicorn --bind 0.0.0.0:$PORT app:app
```

The default database is SQLite, which is enough for a demo. For persistent production data on Render, add a managed PostgreSQL database and set `DATABASE_URL`.
