# Privacy and Data Handling

## MVP design

- No accounts or server-side user database.
- Household profile remains in browser localStorage.
- Children are represented only by age bands.
- No names, birthdates, photographs, precise coordinates, or free-text profile fields are stored.
- Browser locations are rounded to about 1 km and server requests round them again.
- Server logs use request IDs and latency, not coordinates or household profile data.
- No server-side retention is implemented for submitted profiles.

## Data sent per request

Only location, age bands, health flags, commute settings, room dimensions, budget tier,
and selected actions are sent to API endpoints that require them. Free-text notes and RWA
names are sanitized and bounded.

## Consent

The first-run UI presents consent and a not-medical-advice notice. Profile storage can be
cleared by removing the browser's local data.

## India DPDP Act 2023 alignment

The MVP applies purpose limitation, data minimisation, consent notice, and no-unnecessary
retention. It does not claim legal compliance or provide legal advice. A production deployment
should complete legal review, processor terms, retention controls, grievance handling,
breach procedures, and appropriate notices.
