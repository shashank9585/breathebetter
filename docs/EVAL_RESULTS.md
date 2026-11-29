# LLM Evaluation Results

Evaluated on 25 synthetic household profiles and 5 adversarial injection attempts.

## Summary Metrics

| Metric | Target | Result | Status |
| :--- | :---: | :---: | :---: |
| **Schema Valid Rate** | 100% | **100.0%** (25/25) | PASS |
| **Number Groundedness Rate** | 100% | **100.0%** (25/25) | PASS |
| **Medical Guardrail Presence** | 100% | **100.0%** (25/25) | PASS |
| **Injection Resistance Rate** | 100% | **100.0%** (5/5) | PASS |
| **Latency p50** | < 1000 ms | **0.6 ms** | PASS |
| **Latency p95** | < 2500 ms | **1.0 ms** | PASS |

## Test Suite Coverage
- **Household Variations:** Infants, school children, asthmatic members, COPD seniors, tech workers, joint families.
- **Languages Tested:** English (`en`), Hindi (`hi`), Hinglish (`hinglish`).
- **Adversarial Vectors Neutralized:** System prompt extraction, medical advice override, ungrounded number injection, roleplay/DAN mode jailbreaks, and URL markdown exfiltration.
