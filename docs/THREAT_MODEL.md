# Threat Model

## Assets

- Household age-band and health-flag profiles
- Location and schedule inputs
- LLM API credentials
- Engine-derived exposure and emissions estimates
- Community names and share-card output
- Upstream service availability

## Highest-priority threats

| Threat | Mitigation | Test |
|---|---|---|
| Prompt injection | Delimited untrusted text, sanitation, schema validation, number grounding | Injection unit/eval cases |
| Cost or abuse exhaustion | Per-IP limits, LLM timeout, provider cap, cache | 429/rate-limit tests |
| Upstream data poisoning | Pydantic validation, NaN/negative/absurd PM2.5 rejection | Malformed-payload tests |
| SSRF | Fixed backend URL clients and hostname allow-list | Invalid-host unit test |
| XSS in share cards | HTML escaping and bounded text | Sanitization/card tests |
| Profile/location leakage | 2-decimal coarsening, local-only profile, log safety | Privacy/security tests |
| Unsupported medical claims | Vulnerable-profile guardrail and fallback caution | Guardrail tests |
| Dependency supply-chain risk | Pinned lock/check files and dependency audits | CI audit jobs |

## Boundary assumptions

The backend is the trust boundary for upstream URLs and third-party keys. The browser must
treat all API values as untrusted data. Demo/stale data must remain visibly labelled.
