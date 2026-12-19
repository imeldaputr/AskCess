# AskCess development progress

**Last verified:** 2026-12-19  
**Current milestone:** Stabilize the User/Resource foundation, then build AI Request Interpretation.

## Current implementation

| Status | Capability |
| --- | --- |
| Runtime-verified | FastAPI starts, ORM mappers configure, and `GET /health` returns 200. |
| Implemented; integration tests not run | Resource API lists and reads active resources, creates and patches them, and soft-deactivates them. Six pytest cases cover list, create, invalid create, read, update, and soft-delete. |
| Partial | User and Resource models and the latest migration define a nullable manager link, a case-insensitive unique email index, a no-self-manager check, and one nullable resource owner. Both foreign keys use `ON DELETE SET NULL`. Relationships are mapped but their runtime database behavior has not been tested. There is no demo identity/session layer or resource-permission catalog yet. |
| Placeholder | `POST /requests` validates and echoes a duration-based payload. It does not interpret text, persist a request, bind it to a requester, or authorize anything. |
| Planned | Provider-backed interpretation and evaluation; grounded bilingual Policy Assistant/Copilot; deterministic policy; approvals; durable workflow; mock IAM; expiry/revocation; audit and traceability; Next.js UI and deployment. |

## Verification

- Homebrew Git reported a clean `main` tracking `origin/main` before documentation edits. Python syntax checks and ORM mapper configuration passed.
- Effective local PostgreSQL settings resolve to distinct database names on the same host/port, using the same login role. The app uses the development URL; the pytest fixture overrides both the session and Alembic URL with the test URL. Read-only connections confirmed the expected local targets. Separate names route correctly today but do not protect against misconfiguration or establish role-level isolation.
- Alembic has one head, `3dc723f5ccd0`, based on `a3c4398bc8fd`. Development records that head; the test database does not. This checks recorded revisions, not schema drift. Offline upgrade SQL rendered successfully; offline downgrade from head to its parent failed with `CompileError` on an unnamed constraint.
- Pytest collected six tests; no fixtures were executed. The current suite upgrades and downgrades the test schema and deletes Resource rows, so execution was outside the authorized assessment. No migrations, dependency installs, or database writes were performed.

## Findings and technical debt

1. **Migration rollback is broken.** [The ownership revision](../migration/versions/3dc723f5ccd0_add_users_and_resource_ownership.py) tries to drop an unnamed foreign key. PostgreSQL removes the local FK when its owning column is dropped, so the downgrade can omit that explicit constraint drop (including on databases already at head). Also define rollback behavior for names longer than 100 characters before narrowing the column; do not silently truncate them.
2. **Tests are unsafe if the URL is wrong or the database is reused.** [Fixtures](../tests/conftest.py) have no target guard; downgrade to base affects a previously migrated test database, and resource-wide deletion does not clean up users. Separate migration lifecycle checks from API/relationship tests, and use rollback isolation for the latter.
3. **Resource validation disagrees with persistence.** [Schemas](../app/schemas/resource.py) cap names at 100 while the model and latest migration allow 150. PATCH accepts explicit null for non-null name/description columns and passes it through to the commit. Preserve omitted-field behavior and reject explicit nulls at the API boundary.
4. **The starter schema and API are not the MVP contract.** Integer User/Resource IDs, `full_name`, `is_admin`, and `owner_user_id` differ from the UUID, name, role, and owner contract in the specs. Resource names are not unique; classification and the permission catalog are missing. Unauthenticated Resource writes are scaffolding, not MVP admin functionality. The request echo is not the spec's versioned confirmation endpoint. Align or explicitly record substantive deviations before downstream foreign keys and API consumers depend on them.
5. **Bootstrap and README need follow-up.** The seed script is not idempotent and only creates unowned resources; the table-creation script bypasses migration history. [README](../README.md) conveys the intended separation of AI and authorization but describes a future flow in the present tense, omits the implemented/placeholder boundary, and lacks the spec pointer. Keep the existing explanation, label it as target behavior, and add a short status/spec section in a later README edit.

## Next implementation batches

1. **Finish the foundation:** make downgrade render safely, guard integration targets, and isolate test writes. Align Resource validation and decide the compatibility path for the spec's UUID/ownership/catalog shape before adding interpretation references. Seed the minimum identities, owned resources, and permissions used by the interpretation slice. Cover owner/manager relationship round-trips, foreign-key nulling, duplicate email, self-manager rejection, and the PATCH boundaries. Run offline verification first, then migration and integration tests against a verified disposable database after authorization.
2. **Build interpretation next:** implement the versioned `POST /api/v1/requests/interpret` path with bounded input, a deterministic mock provider, and strict structured output. Resolve results against active resources and available permissions; return clarification for missing or ambiguous information and validate expiration in backend code. Bind persisted interpretation records to a demo-session identity, record provider/prompt/version and usage, and add synthetic valid, ambiguous, malformed, and provider-failure cases. Before wiring confirmation, enforce the 15-minute, single-use, requester-bound reference and consume it atomically during request creation. Add an optional real provider and separately report real-model extraction quality. Interpretation never creates or authorizes a request.
3. **Then build policy retrieval and grounded citations**, followed by deterministic authorization and the rest of the workflow. RAG can answer document questions before policy enforcement exists; the requester-specific `explain_policy` tool and its structured decision block depend on the deterministic engine.

## Roadmap change

The [v1.1 roadmap](spec-v1.1.md) originally places real interpretation in M3 and Copilot in M4, after the initial workflow and IAM milestones. Build the interpretation slice and the RAG-only portion earlier, with evaluation cases alongside each AI slice. This changes sequencing, not the authorization boundary or acceptance criteria: enforce deterministic policy and the relevant human approvals before any provisioning.
