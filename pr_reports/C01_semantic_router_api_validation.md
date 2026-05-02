# C01 Semantic Router API Validation

Date: 2026-05-02
Branch: `pr/chiefhurt-progress-c`

## Scope

- Added integration coverage for `POST /api/semantic-router/search`.
- Kept runtime services mocked so the API contract is verified without Qdrant/Infinity.
- Tightened request validation in `routes/semantic_router.py`:
  - unauthenticated requests return `401`;
  - missing, empty, or too-long `query` returns `400`;
  - valid requests pass the trimmed query and current role to the service;
  - runtime failures remain `503`.

## Command

```powershell
py -3 -m unittest tests.integration.test_semantic_router_api
```

## Result

```text
2026-05-02 16:14:44.325 | WARNING  | broker:<module>:41 - Redis host from REDIS_URL is unavailable (redis://redis:6379/0). Using StubBroker fallback.
2026-05-02 16:14:44.331 | WARNING  | main:<module>:35 - SECRET_KEY not set; generated ephemeral key.
...2026-05-02 16:14:44.404 | WARNING  | routes.semantic_router:semantic_router_search:52 - ID: c485f49e-a676-4e63-9160-965fa1359671 Semantic Router unavailable: Qdrant is unavailable
..
----------------------------------------------------------------------
Ran 5 tests in 0.014s

OK
```
