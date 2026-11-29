# Architecture

```text
Browser
  |  coarsened profile/location
  v
React + Vite
  |  /api/v1
  v
FastAPI
  +-- Pydantic request validation and coarsened-location guards
  +-- TTL cache and circuit breakers
  +-- Open-Meteo / optional ground-station data clients
  +-- Pure Python deterministic engines
  +-- LLM provider abstraction
  +-- Sanitized SVG share-card renderer
```

## Trust boundaries

1. The browser stores only the household profile in localStorage and rounds location
   before sending it.
2. The server rounds location again and enforces strict field types and body limits.
3. Upstream APIs are allow-listed and called only by backend clients.
4. Engine JSON is the sole source of numbers supplied to the LLM.
5. The LLM response is Pydantic-validated and number-grounded before rendering.
6. Failed LLM calls use a deterministic English/Hindi/Hinglish template.
7. Share cards receive only aggregate values and sanitized RWA text.

## Data flow

- Live mode: Open-Meteo current/forecast response -> validation -> cache -> engine.
- Demo mode: bundled fixture -> cache -> engine.
- Fallback: stale cache when available, otherwise bundled fixture marked demo/stale.
- Coaching: engine JSON -> one provider call -> schema/number validation -> fallback.
