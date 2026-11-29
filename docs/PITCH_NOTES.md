# Three-Minute Pitch

## Flow

1. Load the four-person Delhi demo household.
2. Show the central, low, and high personal-dose score and microenvironment breakdown.
3. Show the forecast-derived ventilation window or an honest no-safe-window result.
4. Compare two routine swaps using separate exposure and street-emissions meters.
5. Compute room ACH and indoor PM2.5 for the DIY filtration tier.
6. Open the interpolated map and explain the 6-km interpolation caution.
7. Compare at least two route options and close with a sanitised RWA share card.

## Strongest technical points

- The LLM never performs calculations; a pure Python engine owns every number.
- The app grounds coaching in schema validation and number checks, with a deterministic fallback.
- The design separates personal exposure from street emissions and surface their trade-offs.
- Privacy is enforced through local profiles and server/coarsened locations.

## Anticipated judge questions

**Is this more accurate than AQI apps?**
It estimates personal inhaled dose over microenvironments rather than one city-level AQI.
It is not a measurement and has explicitly ranged assumptions.

**Can a cheaper filtration option really work?**
The ladder uses a configured Corsi-Rosenthal estimate and computed ACH. Actual CADR
depends on fan/filter assembly and room conditions.

**Where do citations come from?**
The methodology and config expose sources/status. Assumptions are labelled rather than presented
as peer-reviewed facts.
