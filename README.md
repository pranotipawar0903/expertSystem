# Plant Disease Diagnosis Expert System

Full local web app with:

- Python backend API using only the standard library
- SQLite persistence for diagnosis history
- Premium single-page frontend served by the backend
- Rule-based plant disease diagnosis across 5 crops and 10 diseases

## Run

```bash
python server.py
```

Then open:

```text
http://127.0.0.1:8000
```

## API

### `GET /api/health`
Returns backend health status.

### `GET /api/crops`
Returns available crops.

### `GET /api/symptoms?crop=tomato`
Returns the symptom list for a crop.

### `POST /api/diagnose`

Request body:

```json
{
  "crop": "tomato",
  "symptoms": ["yellow leaves", "brown spots", "dark concentric rings"]
}
```

Response includes:

- Crop details
- Ranked top diagnosis results
- Plain-text report
- Saved diagnosis id

### `GET /api/history?limit=5`
Returns recent diagnosis history from SQLite.
