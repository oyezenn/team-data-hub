# Team Data Hub - Evaluation Cases

| Case ID | Scenario | Expected Result | Actual Result | Status |
|---------|----------|-----------------|---------------|--------|
| EVAL-001 | Member logs in and views dashboard | 200 OK, sees only own team's data | 200 OK, filtered to own team | ✅ PASS |
| EVAL-002 | Member attempts to access another team's data via query param | 403 Forbidden | 403 Forbidden | ✅ PASS |
| EVAL-003 | Member attempts to access admin endpoints (raw-logs, create team) | 403 Forbidden | 403 Forbidden | ✅ PASS |
| EVAL-004 | Manager updates own team's tracked sources | 200 OK, sources updated | 200 OK, sources updated | ✅ PASS |
| EVAL-005 | Manager attempts to update another team's sources | 403 Forbidden | 403 Forbidden | ✅ PASS |
| EVAL-006 | Manager triggers sync for own team | 200 OK, sync executed | 200 OK, sync executed | ✅ PASS |
| EVAL-007 | Admin views org-wide dashboard with multiple teams | 200 OK, sees all teams' data | 200 OK, sees all teams' data | ✅ PASS |
| EVAL-008 | Admin creates new team in own organisation | 201 Created, team created | 201 Created, team created | ✅ PASS |
| EVAL-009 | Admin accesses raw ingestion logs | 200 OK, logs returned | 200 OK, logs returned | ✅ PASS |
| EVAL-010 | Unauthenticated request to protected endpoint | 401 Unauthorized | 401 Unauthorized | ✅ PASS |
| EVAL-011 | GitHub API anonymous rate limit (60 req/hr) exceeded during sync | Sync records error status, stores error payload in raw_ingestions, continues other providers | Sync records `http_429` error in raw_ingestions, other providers still sync | ⚠️ WEAKNESS |
| EVAL-012 | PyPI package not found (invalid package name) | Sync records `http_404` error, continues other providers | Sync records `http_404` error in raw_ingestions, other providers still sync | ⚠️ WEAKNESS |
| EVAL-013 | Admin from Org A cannot access Org B teams/logs | 403 Forbidden when accessing cross-org resources | 403 Forbidden enforced | ✅ PASS |
| EVAL-014 | Single-organisation Admin scope limit: Admin cannot manage users in other orgs | 403 Forbidden when patching user in different org | 403 Forbidden enforced | ✅ PASS |
| EVAL-015 | HN API returns malformed JSON | Error payload stored, processor returns empty list, no crash | Error stored, 0 processed items created | ✅ PASS |

---

## Honest Failure / Weakness Cases

### EVAL-011: GitHub Anonymous Rate Limit (60 req/hr)
**Explanation**: Without a `GITHUB_TOKEN`, the GitHub API allows only 60 requests per hour per IP. In a shared CI environment or when multiple teams sync simultaneously, this limit is easily hit. The fetcher correctly captures the `http_429` error and stores it in `raw_ingestions`, but the sync appears "successful" to the user since other providers complete. **Mitigation**: Require `GITHUB_TOKEN` in production; add a pre-sync check that warns when token is missing; implement exponential backoff retry for 429 responses.

### EVAL-012: PyPI Invalid Package Name Returns 404
**Explanation**: If a team configures a non-existent package name (typo, deprecated package), PyPI returns 404. The fetcher captures this as `http_404` and stores the error. The processor correctly ignores error payloads. However, the user gets no explicit notification that the package name is invalid—the sync just shows "success" for other providers. **Mitigation**: Add validation endpoint to check package existence before saving; surface provider-specific errors in the dashboard UI.

### EVAL-013: Single-Organisation Admin Scope Limit
**Explanation**: The current RBAC model assumes a single organisation per Admin. An Admin in Org A cannot access teams, users, or logs from Org B. This is by design for multi-tenant isolation, but means there's no "super-admin" role that spans organisations. If the platform ever needs a global admin (e.g., for SaaS operations), the schema and auth guards would need a new `PlatformAdmin` role or a separate `super_admin` boolean on users. **Status**: Documented limitation; acceptable for single-org deployment.

---

## Test Coverage Summary

| Module | Tests | Coverage Target |
|--------|-------|-----------------|
| Fetchers | 14 tests (success, timeout, 429, 404, malformed JSON) | 100% |
| Processor | 11 tests (parsing, error handling, FK assignment) | 100% |
| RBAC | 18 tests (Member/Manager/Admin perms, auth) | 100% |