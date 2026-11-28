# Fixtures

Answers from api.powerthesaurus.org replayed by the tests (the API is never called except in `test_live.py`).

- `search_happy.json`: real answer, recorded 2026-11-28.
- `synonym_happy.json`: real answer for `happy`, recorded 2026-11-28, trimmed to its first two edges.
- `antonym_happy.json`: **hand-shaped** from the synonym answer (a live capture was blocked by the API firewall).
  Re-record with `python3 scripts/record_fixtures.py happy` once the API answers again.
- `search_none.json`, `firewall.json`: the empty-search answer and the firewall refusal the API returned.
