# Architecture Decisions

| Decision | Reason |
|----------|--------|
| Pure Python compute engine, no LLM math | Guarantees reproducibility, testability, and transparency |
| parameters.yaml with verified/assumption status | Every constant is auditable; judges can inspect sources |
| Low/central/high ranges throughout | Honest uncertainty; avoids false precision |
| Exposure and emissions always separate | Prevents misleading conflation (cyclists emit less but breathe more) |
| Demo fixtures for Delhi winter smog | Allows offline hackathon demo; fixture is realistic and labelled |
| TTL cache (10 min AQ, 60 min weather) | Respects upstream rate limits; reduces latency |
| Circuit breaker (5 failures, 60s reset) | Graceful degradation if upstream APIs go down |
| Location coarsened to 2 decimal places | ~1 km precision; privacy by design; DPDP alignment |
| Age bands only for children, no names | Privacy minimisation per BUILD_SPEC principle 5 |
| Structlog with no coordinates or profile data | Log safety; request ID used instead |
| pydantic-settings for all env vars | Type-safe config; no hardcoded secrets |
| extra='forbid' on all API schemas | Rejects unknown fields; reduces attack surface |
| SSRF allowlist in settings | Backend never calls user-supplied URLs |
| Corsi-Rosenthal CADR from Christopherson et al. 2021 | Citable published research; marked assumption pending lab test |
| No pseudo-science (plants, tulsi, steam) | Honesty principle; would undermine trust with technical judges |
