# AskCess development progress

**Last verified:** 2026-12-21

**Current milestone:** Complete the request intake slice: text → validated proposal → confirmed request pending policy.

## Current implementation

| Status | Capability |
| --- | --- |
| Runtime-verified | FastAPI starts, ORM mappers configure, and `GET /health` returns 200. |
| Runtime-verified | Resource API lists and reads active resources, creates and patches them, and soft-deactivates them. Integration tests also cover the 150-character name limit and explicit null rejection on PATCH. |
| Runtime-verified foundation | User manager and Resource owner relationships round-trip in PostgreSQL. Both foreign keys use `ON DELETE SET NULL`; case-insensitive email uniqueness and the no-self-manager check are enforced. |
| Placeholder | `POST /requests` validates and echoes a duration-based payload. It does not interpret text, persist a request, bind it to a requester, or authorize anything. |
| Runtime-verified demo | `POST /demo/requests/interpret` turns a documented English sentence pattern into a proposal or clarification using a deterministic mock and an in-memory synthetic catalog. It does not access the database, create a request, or authorize anything. |
| Runtime-verified in PostgreSQL test | `POST /demo/requests/interpret/catalog` uses the same mock extraction with a database-backed catalog. It only proposes access for a single active resource with a matching scoped permission. It does not create requests or authorize access. Use synthetic catalog data only for this demo endpoint. |
| Runtime-verified in PostgreSQL test | Demo login, identity lookup and logout under `/api/v1/auth` support the seeded Alice employee account. The server stores hashed expiring session tokens; write routes check the configured origin. `DEMO_AUTH_ORIGIN` defaults to `http://127.0.0.1:8000`; `DEMO_COOKIE_SECURE` defaults to true and can be disabled for local plain HTTP. |
| Runtime-verified in PostgreSQL test | `POST /api/v1/requests/interpret` stores valid mock proposals against the authenticated requester and resolved catalog IDs. It returns an interpretation reference and a 15-minute confirmation deadline, distinct from the requested access expiration date. It does not store raw input, persist clarifications, or create requests. |
| Implemented; PostgreSQL verification pending | `POST /api/v1/requests` confirms unchanged proposal details, revalidates the catalog, and writes one `PENDING_POLICY` request in the same transaction that consumes the proposal. The date is inclusive in `BUSINESS_TIMEZONE` (defaults to UTC); the stored expiration instant is the next local midnight converted to UTC. The endpoint does not evaluate policy, seek approval, or grant access. |
| Planned | Provider-backed interpretation and evaluation; grounded bilingual Policy Assistant/Copilot; deterministic policy; approvals; durable workflow; mock IAM; expiry/revocation; audit and traceability; Next.js UI and deployment. |

## Verification

- Effective PostgreSQL settings resolve to distinct local development and test databases using the same role. The pytest fixture checks that the test target is the dedicated local database and at Alembic head. Tests use an outer transaction and savepoints, not schema or table cleanup.
- Both offline migration directions rendered successfully after removing the unnamed constraint drop. The authorized upgrade ran only on the test database, from base to `3dc723f5ccd0`. Live downgrade was not run.
- Pytest passed twice in succession: 12 tests in each run, including the empty-catalog check on the second run.
- After applying `65c6254651bc` to PostgreSQL test, all 27 existing tests passed. A PostgreSQL catalog endpoint smoke test returned the expected proposal and verified rollback removed the synthetic resource and permission.
- After applying `7c42fb96e15a` to PostgreSQL test, all 36 then-existing tests passed. A PostgreSQL login smoke test confirmed the seeded Alice account, identity lookup, logout, and rejection of the old session token.
- After applying `0e3c2b8a54df` to PostgreSQL test, all 39 then-existing tests passed. A PostgreSQL smoke test verified saved proposal ownership, catalog IDs, and the 15-minute deadline, then verified rollback.
- All 33 auth, interpretation, and confirmation tests passed without PostgreSQL, including duplicate confirmation, invalid proposals, and rollback after a simulated insert failure. PostgreSQL upgrade and downgrade SQL for `76ab15e20c34` rendered offline. Live confirmation and concurrent submissions on PostgreSQL are not yet verified.

## Findings and technical debt

1. **Rollback has a data limit.** Downgrade narrows resource names back to 100 characters and can fail if longer names exist. It does not silently truncate them.
2. **The starter schema and API are not the MVP contract.** Integer User/Resource IDs, `full_name`, `is_admin`, and `owner_user_id` differ from the UUID, name, role, and owner contract in the specs. Permission records use UUIDs but reference the current integer Resource IDs; convert the foreign key when moving Resources to UUIDs. Resource names are not unique and classification is missing. Unauthenticated Resource writes are scaffolding, not MVP admin functionality. The request echo is not the spec's versioned confirmation endpoint.
3. **Confirmed requests do not retain original text yet.** This is an agreed temporary gap from v1.0; only structured details are retained until there is an original-text retention policy. Confirmation also requires the proposal details to remain unchanged; editing requires a fresh interpretation.
4. **Bootstrap and README need follow-up.** The seed script is not idempotent and only creates unowned resources; the table-creation script bypasses migration history. [README](../README.md) conveys the intended separation of AI and authorization but describes a future flow in the present tense, omits the implemented/placeholder boundary, and lacks the spec pointer.

## Next implementation batches

1. **Verify confirmation on PostgreSQL:** apply the migration to the test database after authorization, then smoke-test the live transaction, including concurrent submissions. Finish MVP UUID alignment, interpretation retention and metadata, shared usage tracking, and optional real-provider evaluation separately.
2. **Then build policy retrieval and grounded citations**, followed by deterministic authorization and the rest of the workflow. RAG can answer document questions before policy enforcement exists; the requester-specific `explain_policy` tool and its structured decision block depend on the deterministic engine.

## Roadmap change

The [v1.1 roadmap](spec-v1.1.md) originally places real interpretation in M3 and Copilot in M4, after the initial workflow and IAM milestones. Build the interpretation slice and the RAG-only portion earlier, with evaluation cases alongside each AI slice. This changes sequencing, not the authorization boundary or acceptance criteria: enforce deterministic policy and the relevant human approvals before any provisioning.
