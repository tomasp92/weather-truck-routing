# Weather-aware truck routing

Compares three routes for a truck by the weather it will meet on each one, at the time it gets there, and recommends the safest.

**Try it: https://weather-truck-routing-demo.onrender.com** (the first trip can take about a minute to be ready, because the free API sleeps when nobody uses it)

- **Back end:** Django 5.2 + Django REST Framework
- **Front end:** React + TypeScript (Vite), Material UI, Leaflet
- **External services:** all free and without API keys (Valhalla, OSRM, Open-Meteo, US National Weather Service, OpenStreetMap)

## Run it

Needs Python 3.11+ and Node 22+. Use two terminals.

```bash
# 1. API on http://localhost:8000
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements-dev.txt
python manage.py migrate
python manage.py runserver

# 2. App on http://localhost:5173
cd frontend
npm install
npm run dev
```

Tests: `pytest` in `backend`, `npm test` in `frontend`. They never use the network. Style: `ruff check .` and `ruff format .` in `backend`, `npm run lint` in `frontend`. GitHub Actions runs everything on every push.

## How it works

1. **Routes.** Valhalla's truck profile gives up to three alternatives. If there are fewer, the API asks again through points beside the direct line and keeps the results that are really different roads.
2. **Checkpoints.** One at the origin, one every 10, 25 or 50 miles, and one at the destination. The ETA comes from the travel time of each stretch of road, not from an average speed.
3. **Weather.** The hourly forecast at each checkpoint for its ETA.
4. **Risk.** The worst of wind, rain and snow, then raised by the load rules (`backend/routing/services/risk.py`).
5. **Recommendation.** Fewer Severe miles, then fewer High miles, then lower average risk, then shorter time (`recommendation.py`).
6. **Heatmap.** Risk on a grid around the routes for each hour from 0 to 48 after departure.

Checkpoints show the risk when the truck arrives. The heatmap shows the whole corridor at one moment.

```
backend/routing/
  views.py, serializers.py    HTTP and validation
  adapters/                   one file per external API
    __init__.py               which provider is used for each need
    base.py                   what the app expects from each provider
  services/
    risk.py                   thresholds and load rules (pure)
    recommendation.py         route summary and ranking (pure)
    route.py, route_finder.py a route, and the search for three different ones
    forecast.py, places.py    weather and place search, cached
    quota.py                  keeps the app inside the weather provider's limit
    planner.py, heatmap.py    put the pieces together
frontend/src/
  App.tsx                     the trip plan and the main panels
  hooks/                      state and requests, one custom hook per concern
  components/                 page layout, form, map and its layers, route cards
```

| Endpoint | Purpose |
|---|---|
| `GET /api/health/` | Says that the server is up |
| `GET /api/geocode/?q=` | US place search |
| `POST /api/routes/plan/` | Routes, checkpoints, risk and recommendation |
| `GET /api/routes/heatmap/?plan_id=` | Risk per grid cell for hours 0 to 48 |

## Assumptions

- **Checkpoint spacing.** "Every 10 / 25 / 50 miles" is read as an interval the user chooses, applied along the whole route.
- **Gaps between ranges** (such as 34.5 mph): lower limits are inclusive, so a value stays in a level until the next one starts. Exactly 1.00 in/h of rain and 3.0 in/h of snow are Severe, because No Travel is "more than" those values.
- **Wind** is the sustained wind. Gusts are shown but not scored.
- **Rain** includes showers. An hourly total in inches is used as the rate in in/h.
- **Miles per risk level.** Each checkpoint stands for the road up to halfway to its neighbours.
- **Average risk** is weighted by miles, from 0 (Low) to 4 (No Travel).
- **No Travel.** One such checkpoint makes the route not viable. It is still shown. If no route is viable, nothing is recommended.
- **Departure** is in the origin's local time, up to 10 days ahead, so that the forecast covers the trip and the slider.
- **Places** are limited to the US. They come from a list of cities with more than 500 people, from [GeoNames](https://www.geonames.org) (CC BY 4.0). Open-Meteo is asked for smaller towns, and a typo such as "denvr" gets the most similar names. `backend/scripts/build_us_cities.py` updates the list.

## Trade-offs and limits

- **Long trips use car travel times.** Valhalla's public server rejects trips over 932 miles in a straight line, so trips over 880 miles use OSRM, which has no truck profile. The app says which one was used.
- **Generated alternatives** can include a visible detour, because they are forced through a point beside the direct line.
- **The heatmap sends all 49 hours at once** (about 20 KB). The slider then needs no requests, and only the cells that change are redrawn, on a canvas.
- **The heatmap grid gets coarser on long trips**, to stay within 150 cells. Open-Meteo's free plan allows 600 locations per minute.
- **The weather quota is counted in points**, not requests: a long trip uses most of a minute's 600. When it runs out, the API answers 503 and says how many seconds to wait.
- **The US National Weather Service is the backup** when Open-Meteo fails or its quota runs out. On a shared host this can be often, because the quota is per IP address. Its rain and snow come as totals of about six hours, which are split evenly, so short bursts look milder. They reach three to seven days ahead, depending on the area; a trip beyond that gets an error, never a guess.
- **Very long trips widen the checkpoint interval** for the same reason, and the app says so.
- **Rest stops** and hours-of-service rules are not part of the ETA.
- **Cache:** routes for 24 hours (5 minutes if a routing service failed), weather for 30 minutes per 0.1° cell. It lives in memory; several processes would need Redis.
- **The public routing and map servers** are fine for a demo. Production would need its own instances or a paid plan.

## Deploy

One container serves the API and the built front end, so CORS is not needed.

```bash
docker build -t truck-routing .
docker run -p 8000:8000 -e DJANGO_SECRET_KEY=change-me -e DJANGO_ALLOWED_HOSTS=localhost truck-routing
```

To deploy it for free on [Render](https://render.com), create a Blueprint from this repository: `render.yaml` has the whole setup. There the page is a static site apart from the API, and `CORS_ALLOWED_ORIGINS` lets it in. A free API sleeps after 15 minutes without visits and takes about a minute to wake up; the page opens at once and says so. Saved plans are lost then, which only means planning the trip again.

The API limits requests per IP address. Behind a proxy or load balancer, set `DJANGO_NUM_PROXIES` to how many there are; otherwise all users count as one.
