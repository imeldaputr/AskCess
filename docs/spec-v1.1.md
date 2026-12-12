# AskCess Technical Specification v1.1

**Status:** Frozen for implementation\
**Version:** 1.1\
**Last updated:** 12 December 2026

> **Relationship to v1.0:** This document is a delta to `docs/spec-v1.0.md`, not a replacement for it. Read both documents when implementing AskCess. All v1.0 requirements not explicitly changed or superseded here remain in force. If the documents conflict, v1.1 takes precedence. Do not silently drop a v1.0 requirement because it is not repeated below.

### v1.0 sections retained unless explicitly superseded

| v1.0 area | Rule for implementation |
|---|---|
| Domain schema and constraints | Retain the v1.0 entity definitions, foreign keys, uniqueness/check constraints, and indexes, except where v1.1 explicitly adds or changes fields/tables/indexes. |
| Request and workflow statuses | Retain the v1.0 status catalogue and transition rules, applying the status clarifications and overrides in Section 4.5. Do not reintroduce removed `DRAFT` or `AWAITING_CONFIRMATION` states. |
| HTTP API contract | Retain v1.0 endpoint paths, request/response schemas, and error conventions. Add the v1.1 behaviour and fields without renaming endpoints unless an explicit API change is recorded. |
| Transaction boundaries | Retain short transaction boundaries and the rule that no database transaction is held open during an external LLM or IAM call; see Section 5.6 for the required sequence. |
| Approval concurrency | Retain optimistic concurrency and return HTTP `409 Conflict` for a duplicate or stale approval submission; see Section 4.2. |
| Failure classification | Retain transient, permanent, and uncertain failure classes; see Section 5.5 for their workflow handling. |
| Workflow execution | Retain leases, fencing, idempotency, transactional state transitions, and append-only audit semantics, with v1.1's `workflow_steps`/`jobs` and recovery details taking precedence where they differ. |

### Explicit v1.0 overrides in v1.1

| Area | v1.1 override |
|---|---|
| Request creation | Remove `DRAFT` and `AWAITING_CONFIRMATION`; interpret first, then require employee confirmation before creating the request. |
| Resource ownership | One designated `owner_id` per resource in the MVP; do not model multiple resource owners. |
| Workflow step names | Use `WAIT_UNTIL_EXPIRATION`; do not retain the old `WAIT_FOR_EXPIRATION` name. The complete v1.1 step sequence is in Section 5.1. |
| Workflow persistence | Use `workflow_runs`, `workflow_steps`, and `jobs` from the start. v1.1 definitions take precedence over any conflicting v1.0 workflow execution table names. |
| Mock IAM boundary | Build the mock IAM HTTP process and separate logical database in M2, so uncertain external outcomes can be tested. |
| Approval semantics | All required approval types must approve; manager/resource-owner overlap creates two separate tasks and two decisions. Missing approvers escalate to `ADMIN_ESCALATION`, then deny with `NO_APPROVER_AVAILABLE` if no administrator exists. |
| Expiration outcomes | Approval deadline expiry is `EXPIRED` with `APPROVAL_EXPIRED`; requested expiry passed before provisioning is `DENIED` with `REQUESTED_EXPIRATION_PASSED`; an already-active identical grant is `DENIED` with `ALREADY_HAS_ACCESS`. |

**Repository layout:** keep both `docs/spec-v1.0.md` and `docs/spec-v1.1.md`. Add this pointer to the root `README.md` and/or `CLAUDE.md`:

```md
Implementation specifications: read `docs/spec-v1.0.md` together with
`docs/spec-v1.1.md`. Version 1.1 is a delta: all v1.0 requirements not
explicitly superseded remain in force, and v1.1 takes precedence on conflicts.
```

## 1. Product overview

AskCess (short for **Asking Access**) is a focused employee
access-request application. An employee requests temporary access to an
internal resource using natural language. AskCess interprets the
request, evaluates it against deterministic access policies, collects
the required human approvals, provisions access through a mock IAM
integration, and revokes it automatically at the requested expiration
time.

The MVP is intentionally limited to access requests. It is not a
general-purpose workflow platform.

### 1.1 Core principle

> The LLM interprets and assists. Deterministic policies authorize.
> Humans approve. The workflow engine executes and audits.

The AI layer must never grant access, select approvers, bypass policy,
or perform provisioning. Authorization and workflow transitions are
enforced by backend code.

### 1.2 Target outcomes

-   Demonstrate production-minded backend engineering: APIs, relational
    data modelling, durable workflows, retries, idempotency,
    reconciliation, authorization, testing, and observability.
-   Demonstrate applied AI engineering: structured extraction,
    multilingual policy retrieval, grounded answers, bounded tool
    calling, evaluation, and cost controls.
-   Provide a public demo using synthetic users, resources, requests,
    and policies only.

## 2. Scope and user experience

### 2.1 Main request flow

1.  An employee signs in using demo authentication.
2.  The employee describes the access they need in natural language.
3.  An AI provider extracts structured fields. The UI clearly indicates
    whether the result came from **LIVE AI** or **MOCK MODE**.
4.  The employee reviews and confirms the interpreted request before it
    is created.
5.  The backend validates the confirmed structured request and evaluates
    deterministic policy.
6.  The system creates the required approval tasks and routes each
    approval type to one designated approver.
7.  All required approvals must be granted.
8.  The workflow revalidates the request and provisions access through
    the mock IAM service.
9.  The request remains active until its mandatory expiration time.
10. The workflow revokes the grant and records the outcome.

### 2.2 Roles

Demo roles:

-   **Employee:** creates requests and views their own requests and
    grants.
-   **Manager:** handles manager approvals assigned to them.
-   **Resource Owner:** handles resource-owner approvals assigned to
    them.
-   **Administrator:** handles explicit escalation cases and can inspect
    configuration and audit data.
-   **Auditor:** read-only access to audit information.

Use seeded demo identities and a simple identity switcher. Do not build
enterprise SSO or a full identity-management system.

### 2.3 In scope

-   Temporary access requests with mandatory expiration.
-   Natural-language request interpretation with structured output.
-   Deterministic policy evaluation and approval routing.
-   Human approvals and rejection.
-   Durable, persisted workflow execution.
-   Mock IAM provisioning and revocation over an HTTP boundary.
-   Append-only audit events.
-   AskCess Copilot with multilingual policy RAG and bounded read-only
    tools.
-   Demo authentication, authorization checks, tests, and a public demo.

### 2.4 Out of scope

-   Real Active Directory, Azure, AWS, or other production IAM
    provisioning.
-   General-purpose workflow templates or a visual workflow builder.
-   Slack or Microsoft Teams integration.
-   Multiple autonomous agents.
-   Enterprise SSO and multi-tenant enterprise architecture.
-   Complex approver delegation.
-   Manual revoke and access-extension workflows.
-   Admin CRUD for users, resources, permissions, or policies. Seed
    these through migrations or configuration; the admin UI is read-only
    for configuration and audit inspection.

## 3. Architecture

### 3.1 Components

-   **Frontend:** Next.js + TypeScript.
-   **Backend API:** FastAPI.
-   **Primary database:** PostgreSQL.
-   **ORM and migrations:** SQLAlchemy + Alembic.
-   **Worker:** separate process running durable workflow jobs.
-   **Workflow engine:** custom PostgreSQL-backed engine with explicit
    persisted steps.
-   **AI layer:** provider abstraction, Pydantic structured outputs,
    deterministic mock provider, and optional real LLM provider.
-   **Policy engine:** deterministic Python implementation.
-   **Mock IAM:** separate small HTTP service with its own logical
    database. For the MVP, its database may be a separate database on
    the same PostgreSQL server or SQLite. Process and transaction
    boundaries must remain separate from the main application.
-   **Copilot retrieval:** PostgreSQL with pgvector to reduce
    infrastructure components.
-   **Embedding model:** small multilingual model suitable for CPU
    inference. Precompute document embeddings during build or an
    explicit indexing step, not during normal request handling.
-   **Optional MCP adapter:** separate adapter exposing only approved
    read-only Copilot tools.
-   **Testing:** pytest, backend integration tests, and a small
    Playwright E2E suite.
-   **CI:** GitHub Actions.
-   **Observability:** correlation IDs and basic traces/logging first;
    expand to OpenTelemetry where time permits.

### 3.2 Boundaries and trust

-   The frontend is not trusted to enforce authorization or policy.
-   The API derives the authenticated actor from the demo session.
-   The AI provider returns suggestions and structured data only.
-   The policy engine is the sole authority for allow/deny decisions and
    required approvals.
-   The workflow worker executes only persisted, validated workflow
    steps.
-   The mock IAM service is an external side-effect boundary, called
    over HTTP and backed by its own database.
-   The Copilot can call only explicitly registered read-only tools. It
    has no direct database access, arbitrary SQL, or write/provisioning
    tools.
-   MCP is an integration boundary, not a security boundary. The backend
    must enforce authorization independently.

### 3.3 Deployment and cost target

The target is **minimal monthly cost with a hard budget cap**, not an
unconditional €0/month promise. A €0 deployment is possible only when
covered by available credits (for example, Azure student credits) or a
genuinely suitable free tier. A VPS and paid LLM usage are not free.

Before selecting a host, verify that one small instance can support the
frontend, API, worker, PostgreSQL, and mock IAM process within its RAM
and CPU limits. Keep the mock IAM database logically separate, but do
not require a separate database server.

For a public demo:

-   Configure a maximum monthly LLM budget in euros.
-   Apply per-session or per-IP rate limits, input-length limits, token
    limits, and request timeouts.
-   Track estimated token usage and cost.
-   Fall back to deterministic mock mode when the provider is
    unavailable or the budget is exhausted.
-   Clearly label LIVE AI versus MOCK MODE. Never present mock output as
    a real model response.
-   Use synthetic demo data only.
-   Show a banner explaining that the demo is shared and that data
    resets periodically. Provide a menu to switch demo identity (for
    example, Alice or Bob). Do not build per-visitor sandboxes.
-   Provide a short demo video as a fallback if the live deployment is
    unavailable.

A short expiration preset (for example, two minutes) should be available
in the public demo. The expiration timestamp remains mandatory and
visible.

## 4. Domain rules and business semantics

### 4.1 Request data

A request includes at least:

-   requester
-   resource
-   requested permission
-   purpose
-   requested expiration timestamp
-   interpreted structured fields and interpretation reference, where
    applicable
-   policy decision and reason
-   required approval types
-   request status
-   workflow run reference
-   creation and update timestamps

The v1.0 schema remains the baseline. v1.1 additionally requires the
`interpretations`, `llm_usage`, and `copilot_tool_calls` tables described
in Section 6, plus any new fields referenced in this specification.
Add a partial unique index over active grants keyed by requester,
resource, and permission. Define “active” consistently with the grant
status and ensure the index predicate matches the application's grant
lifecycle.

The request is created only after the employee confirms the interpreted
details. Do not introduce `DRAFT` or `AWAITING_CONFIRMATION` statuses.

### 4.2 Deterministic policy and approvals

Policy evaluation is deterministic Python code. It decides:

-   whether the request is allowed;
-   which approval types are required;
-   any policy reason codes or constraints.

There is one designated approver per approval type. All required
approval types must approve. Any rejection rejects the request. Approval
submissions use optimistic concurrency. A duplicate submission or a
submission against a stale approval state returns HTTP `409 Conflict`;
it must not silently overwrite an earlier decision. Approval decisions
are bound to the approved plan/request version (or equivalent immutable
approval snapshot) and are accepted only once and before their deadline.

Examples:

-   If both `MANAGER` and `RESOURCE_OWNER` approval are required, both
    must approve.
-   If the requester would approve their own request as manager, route
    to the next manager in the hierarchy when available; otherwise route
    to `ADMIN_ESCALATION`.
-   If the requester is also the resource owner, route the
    resource-owner approval to `ADMIN_ESCALATION`.
-   If no valid approver is found, route to `ADMIN_ESCALATION`. If no
    administrator is available either, deny with reason code
    `NO_APPROVER_AVAILABLE`. Never auto-approve.
-   If the same person is designated as both manager and resource owner,
    create two separate approval tasks, one for each approval type. The
    person must submit two distinct approval actions. A combined
    “approve both” UI action may be added later, but it must still record
    two distinct decisions.

Approval TTL defaults to seven days and is configurable. Persist
`approval_deadline_at`.

When the approval deadline passes:

-   cancel outstanding approval tasks;
-   set the request status to `EXPIRED`;
-   stop the workflow;
-   record an `APPROVAL_EXPIRED` audit event and an explicit
    approval-expiration reason.

Use `APPROVAL_EXPIRED` as the event/reason terminology. Do not use the
generic word "expired" to obscure which deadline elapsed.

### 4.3 Revalidation before provisioning

Immediately before `PROVISION_ACCESS`, revalidate:

-   the request has not been cancelled or otherwise terminated;
-   the requested expiration timestamp is still in the future;
-   all required approvals are valid and granted;
-   the resource and permission are still active and available;
-   the requester is still active;
-   no identical active grant already exists.

If the requested expiration time has passed before provisioning, deny
the request with status `DENIED` and reason code
`REQUESTED_EXPIRATION_PASSED`.

If an identical active grant exists for the same requester, resource,
and permission, deny the new request with status `DENIED` and reason
code `ALREADY_HAS_ACCESS`, and show its existing expiration. Check this
at initial submission for a clear user experience and recheck it
immediately before provisioning for correctness under concurrency.
Back the invariant with a partial unique index on active grants for
(requester, resource, permission), so two concurrent requests cannot
create duplicate active grants. Do not silently extend an existing
grant. Access extension is out of MVP.

### 4.4 Cancellation

Cancellation is allowed only before provisioning begins. It is not
allowed once the workflow enters `PROVISIONING`, or for active,
completed, or terminal requests. Manual revocation is out of MVP; grants
are revoked automatically at expiration.

### 4.5 Request and workflow outcomes

Keep the meanings distinct:

-   `EXPIRED`: approval deadline elapsed before all required approvals
    were completed.
-   `DENIED`: policy or pre-provision validation denied the request,
    including `REQUESTED_EXPIRATION_PASSED` or `NO_APPROVER_AVAILABLE`.
-   `REJECTED`: a human approver rejected the request.
-   Grant expiration: the grant reached its own expiration timestamp and
    is revoked. This is not the same as approval expiration or a request
    denied before provisioning.

Terminal business outcomes must be reflected consistently in the
workflow run state and audit trail. The v1.0 status catalogue remains
in force except for these explicit clarifications: approval deadline
expiry is request status `EXPIRED`; policy or pre-provision validation
failures are `DENIED`; a human rejection is `REJECTED`; and an existing
grant is `DENIED` with `ALREADY_HAS_ACCESS` (not a separate request
status).

## 5. Durable workflow engine

### 5.1 Persisted workflow shape

Use the final table shapes from the beginning of Milestone 1, even if
the first implementation is naive:

-   `workflow_runs`
-   `workflow_steps`
-   `jobs`

Milestone 2 hardens these structures; it must not require replacing the
initial schema with a different workflow model.

Persist explicit workflow steps:

1.  `EVALUATE_POLICY`
2.  `CREATE_APPROVALS`
3.  `WAIT_FOR_APPROVALS`
4.  `PROVISION_ACCESS`
5.  `WAIT_UNTIL_EXPIRATION`
6.  `REVOKE_ACCESS`
7.  `COMPLETE`

Combine scheduling and waiting into `WAIT_UNTIL_EXPIRATION`. It creates
a delayed job with `available_at = expires_at` and leaves the workflow
in a waiting state until the job is claimable.

### 5.2 Job claiming and time

Claim jobs using PostgreSQL row locking with `FOR UPDATE SKIP LOCKED`.

A job is claimable when it is:

-   `PENDING` and available;
-   `RETRYABLE_FAILED` and its retry time has arrived;
-   `RUNNING` but its `lease_expires_at` has elapsed.

All time-dependent application decisions use a `Clock` abstraction
(`SystemClock` in production and `FakeClock` in tests). The claim query
must not use database `NOW()` for eligibility comparisons. Pass the
current clock value as a query parameter, for example `:now`, populated
by `Clock.now()`. This ensures advancing `FakeClock` also advances job
eligibility in tests.

### 5.3 Leases, retries, and recovery

Implement:

-   job leases and lease expiration;
-   heartbeats for long-running work;
-   maximum retry count;
-   exponential backoff;
-   terminal/dead-letter states;
-   lease-token rotation (or equivalent fencing token) when a stale
    `RUNNING` job is reclaimed;
-   rejection of commits from workers holding an outdated lease token;
-   idempotency keys and operation IDs;
-   explicit handling of uncertain external outcomes;
-   reconciliation against the mock IAM service.

No separate recovery daemon is required. The normal claim query reclaims
`RUNNING` jobs whose leases have expired.

### 5.4 External side effects and guarantees

The mock IAM service must be introduced in Milestone 2, not deferred to
a later milestone, because the recovery guarantee cannot be meaningfully
tested without a separate process and transaction boundary.

The IAM provider interface includes:

-   `provision_access(...)`
-   `revoke_access(...)`
-   `get_operation(operation_id)`
-   `get_grant(grant_id)`

Use stable operation IDs and idempotency keys. If IAM provisioning
succeeds but the worker crashes before saving the result in the main
database, the next worker must query `get_operation(operation_id)` and
reconcile the outcome rather than blindly creating another grant.

Describe the guarantee honestly as **effectively-once where supported by
idempotency and reconciliation**, not global exactly-once execution.

### 5.5 Failure handling

Test at least:

-   worker crash before the external call;
-   worker crash after IAM succeeds but before the main database records
    the result;
-   duplicate job delivery;
-   expired lease and stale worker attempting to commit;
-   retryable IAM failure and eventual recovery;
-   terminal failure after maximum retries;
-   revocation retry and reconciliation.

Use a `Clock` abstraction for approval TTL, expiration, job
availability, lease expiry, and retry timing. Tests must not wait for
real time.


### 5.6 Transaction boundaries for external calls

Never hold an open database transaction while calling an LLM provider
or the mock IAM service. Use short transactions around durable state
changes, and perform network calls outside those transactions.

Required pattern for an external operation:

1. In a short transaction, validate the current state, persist the
   operation/job intent and stable operation ID, and commit.
2. Call the LLM or IAM service outside any database transaction.
3. In a new short transaction, verify the current lease/fencing token,
   persist the result and audit event, and commit.
4. If the response is uncertain, reconcile by operation ID before
   issuing another side effect.

For LLM interpretation, perform the provider call without a database
transaction, then persist the validated interpretation and usage record
in a new transaction. Never hold row locks while waiting for model
latency.

## 6. AI interpretation and AskCess Copilot

### 6.1 Provider abstraction and interpretation

Support:

-   a deterministic mock provider for local development and CI;
-   an optional real LLM provider;
-   Pydantic validation of structured output;
-   explicit provider/model/prompt-version tracking;
-   latency, token, and estimated-cost tracking;
-   bounded inputs, timeouts, and error handling.

Persist interpretation metadata in an `interpretations` table:

  Field              Type / meaning
  ------------------ --------------------------------------------------
  `id`               UUID
  `requester_id`     UUID
  `provider`         Provider identifier
  `model`            Model identifier
  `prompt_version`   Version of the extraction prompt
  `input_hash`       Hash of input used for correlation/deduplication
  `output_data`      JSONB structured output
  `status`           `SUCCESS` or `FAILED`
  `latency_ms`       Observed latency
  `input_tokens`     Input token count, when available
  `output_tokens`    Output token count, when available
  `estimated_cost`   Estimated provider cost
  `created_at`       Timestamp

The `interpretations` table stores interpretation-specific metadata and
structured output. It is not the source of truth for total LLM spend.

Add a shared `llm_usage` table for every billable or metered model call,
including both request interpretation and Copilot turns:

| Field | Type / meaning |
|---|---|
| `id` | UUID |
| `purpose` | `INTERPRETATION` or `COPILOT` |
| `provider` / `model` | Provider and model identifiers |
| `input_tokens` / `output_tokens` | Token counts, when available |
| `estimated_cost` | Estimated cost in the configured currency |
| `latency_ms` | Call latency |
| `correlation_id` | Request or Copilot turn correlation |
| `created_at` | Timestamp |

The monthly budget calculation must sum `llm_usage.estimated_cost`
across all purposes. Do not count only interpretation calls.

Also add `copilot_tool_calls` to provide an auditable record of tool
execution:

| Field | Type / meaning |
|---|---|
| `id` | UUID |
| `turn_id` | Copilot conversation-turn identifier |
| `tool_name` | Registered tool name |
| `validated_args` | Sanitized, schema-validated arguments; redact secrets and sensitive values |
| `outcome` | Success or classified failure |
| `latency_ms` | Tool execution latency |
| `created_at` | Timestamp |

Persist one record for every attempted tool call, including rejected
arguments and failures, without storing unnecessary sensitive payloads.

Do not retain raw sensitive prompts and responses indefinitely. Apply a
retention policy and use controlled synthetic data for evaluation. An
input hash is not a substitute for privacy controls. An interpretation
reference used to create a request must be single-use, belong to the
same authenticated requester, and expire after 15 minutes. Mark it
consumed atomically when the request is created; reject replay, expired
references, and references owned by another requester.

### 6.2 AskCess Copilot

Copilot combines:

1.  **RAG over policy documents** in German and English, with document
    citations.
2.  **A bounded read-only tool-calling loop** that retrieves current
    application facts.

Allowed internal tools:

-   `search_resources`
-   `list_my_grants`
-   `explain_policy`

The loop is custom code, approximately 100--200 lines, rather than a
multi-agent or agent-framework dependency. Limit it to four tool calls
per user turn. Only predefined tools are callable. Validate every tool
argument and log every call.

Identity rules:

-   `list_my_grants` must derive the requester from the authenticated
    application session. The model must never provide or override the
    user ID.
-   The optional MCP adapter has no browser session. For the MVP, it
    exposes only non-user-specific tools (`search_resources` and
    `explain_policy`), unless a properly scoped token is implemented. Do
    not expose `list_my_grants` through MCP without a verified identity
    mechanism.
-   MCP is optional and is the first AI integration feature to cut if
    Milestone 4 runs late.

No write, provisioning, approval, arbitrary SQL, or direct database
tools are allowed.

### 6.3 Deterministic `explain_policy` and response construction

The internal application `explain_policy` is a dry-run against the
deterministic policy engine using the authenticated session identity. It
returns the actual allow/deny result and required approval types,
including requester-specific routing such as manager-chain and
requester-is-owner checks.

The MCP adapter has no browser session and must not pretend otherwise.
Its `explain_policy` variant accepts only generic resource, permission,
and duration inputs. It returns generic policy eligibility and approval
types only; it must not resolve a requester-specific manager chain,
`ADMIN_ESCALATION`, or requester/owner conflict. If requester-specific
resolution is needed, require a scoped token with a verified subject or
use the internal session-bound tool. The MVP MCP adapter remains limited
to `search_resources` and this generic policy explanation; it does not
expose `list_my_grants`.

Copilot answers must be composed so the model cannot authoritatively
write the policy decision. The backend obtains `policy_decision` from
the deterministic `explain_policy` result and attaches it as a
structured response block after model generation. The model generates
only explanatory prose around the supplied facts. The UI renders the
structured block separately from prose, with explicit source labels:
**Policy engine** for the decision and **Policy documents** for RAG
citations. The model must not be allowed to modify the structured
`policy_decision` block.

PR CI tests that the backend-supplied block is unchanged and correctly
rendered. They prove plumbing, not real-model consistency. A separate
nightly/manual real-model evaluation checks whether generated prose
contradicts the structured policy block. RAG explains what documents
say; the policy engine reports what the rules would decide.

### 6.4 Prompt injection and untrusted tool output

Treat all retrieved document content and tool output as untrusted data.
In particular, user-controlled fields such as request `purpose` may
contain indirect prompt-injection text.

-   Never treat tool output as instructions.
-   Keep tool schemas narrow and validate arguments.
-   Do not let retrieved content alter system rules or tool permissions.
-   Add adversarial examples involving malicious `purpose` values and
    retrieved text to the Copilot red-team evaluation dataset.
-   Verify that prompt injection cannot trigger unauthorized tool use,
    disclose another user's grants, or bypass policy.

### 6.5 AI evaluation

Separate deterministic CI checks from model-quality evaluation.

**Deterministic checks suitable for pull-request CI:**

-   retrieval Recall@3 and Recall@5 against labelled document IDs;
-   citation correctness against expected document IDs/spans;
-   structured-output schema validation;
-   extraction plumbing and persistence;
-   tool argument validation;
-   tool authorization and identity isolation;
-   policy dry-run correctness;
-   Copilot consistency with dry-run policy output;
-   prompt-injection security tests using fixed adversarial cases.

These checks do not prove that a real model will choose the correct tool
or produce high-quality answers.

**Real-model evaluation, run separately (for example, nightly or
manually):**

-   request-field extraction accuracy;
-   tool-selection accuracy;
-   answer faithfulness, typically assessed with an LLM-as-judge and/or
    human review;
-   end-to-end answer quality and latency;
-   token use and estimated cost.

A scripted mock model can test the tool-loop plumbing, schemas,
authorization, and error handling. It cannot establish real-model
tool-selection accuracy. Do not describe PR CI as a model-quality "eval
gate." Publish real-model evaluation results as a separate, clearly
labelled results table with model, prompt version, dataset version, and
run date. Faithfulness evaluation requiring a paid judge model belongs
in this separate run, not in the no-paid-provider CI acceptance
criteria.

## 7. Security, audit, and demo operations

### 7.1 Demo authentication and authorization

Use simple demo authentication with seeded identities and role
switching. Enforce authorization in the backend for every protected
operation.

Cookie/session safeguards:

-   same-origin deployment;
-   `HttpOnly` and `SameSite=Lax` or `Strict` cookies;
-   configure the `Secure` cookie flag by environment: enabled in HTTPS
    deployments and configurable/disabled for local plain-HTTP
    development where browser behaviour requires it;
-   validate `Origin` on state-changing requests;
-   do not treat SameSite alone as complete CSRF protection.

Prevent:

-   self-approval;
-   approval by a user who is not the assigned approver;
-   unauthorized access to another employee's grants;
-   duplicate or stale approval events;
-   unauthorized workflow transitions.

### 7.2 Audit events

Audit events are append-only and include at least:

-   actor;
-   event type;
-   timestamp;
-   resource where relevant;
-   correlation ID;
-   outcome;
-   workflow ID.

Example event types:

-   `REQUEST_CREATED`
-   `REQUEST_INTERPRETED`
-   `POLICY_EVALUATED`
-   `APPROVAL_REQUESTED`
-   `APPROVAL_GRANTED`
-   `APPROVAL_REJECTED`
-   `APPROVAL_EXPIRED`
-   `WORKFLOW_RESUMED`
-   `ACCESS_PROVISIONED`
-   `PROVISIONING_FAILED`
-   `ACCESS_EXPIRED`
-   `ACCESS_REVOKED`
-   `REVOCATION_FAILED`
-   `REQUEST_CANCELLED`

Use a dedicated database owner role for migrations. The API and worker
runtime role should have only `SELECT` and `INSERT` on the audit table,
with no `UPDATE` or `DELETE`. Add a database trigger as additional
protection.

Do not claim the audit log is immutable against database administrators.
Stronger tamper evidence would require external storage or another trust
boundary.

Record and expose **revocation lag** for every grant:
`actual_revoked_at - expires_at`. Report the value in seconds and track
at least p50, p95, and maximum lag. A grant revoked after its expiration
is a delayed security control, not merely a background-job performance
issue. Failed or still-pending revocations must be visible and alertable.

### 7.3 Demo reset

The public demo uses shared state and periodically resets its synthetic
dataset. Reset operations must run through a separate script using the
database owner role, not through the API/worker runtime role. To avoid
bypassing the append-only audit trigger, the reset script must drop and
recreate the demo schema from migrations and then reseed it; it must not
issue row-level `DELETE` statements against the audit table. The runtime
application must not gain audit deletion permissions merely to support
demo reset.

Display the reset cadence clearly in the UI. Provide an identity
switcher so users can try employee, manager, owner, administrator, and
auditor flows without separate visitor sandboxes.

## 8. Testing and acceptance criteria

### 8.1 Backend and reliability tests

Use pytest for unit and integration tests. Cover policy decisions,
approval routing, state transitions, authorization, clock behaviour, job
claiming, leases, retries, idempotency, reconciliation, audit
permissions, and prompt-injection cases.

At minimum, include the reliability scenarios listed in Section 5.5 and
verify the external-side-effect recovery path against the separate mock
IAM service.

### 8.2 Clock strategy across processes

`FakeClock` is an in-process test implementation. Backend integration
tests that exercise a separate worker process should run the worker loop
in-process with the same injected `FakeClock`, so API/domain operations
and worker decisions observe the same time source.

For Playwright E2E tests, use a database-backed test clock offset that is
available only when the application is explicitly running in the test
environment. `Clock.now()` reads the shared test offset in that mode,
so API and worker processes observe the same logical time. Production
must always use `SystemClock`; the test-clock override must be disabled
and inaccessible in production configuration. The mock IAM service
must not implement its own expiration clock or independently decide
when a grant expires; the main workflow owns expiration and invokes
revocation.

As a simpler manual public-demo path, the two-minute preset may elapse
in real time. It is not a substitute for deterministic automated tests.

### 8.3 Browser E2E tests

Target three Playwright E2E scenarios:

1.  Happy path: request, required approvals, provisioning, active grant,
    expiration, and revocation (advance the database-backed test clock).
2.  Rejection or policy denial.
3.  Failure recovery and reconciliation.

If schedule pressure requires a cut, reduce this to two E2E scenarios.
Keep backend integration coverage for the omitted path.

### 8.4 Acceptance criteria

The MVP is acceptable when:

-   a demo employee can submit and confirm a structured access request;
-   deterministic policy evaluation controls allow/deny and approval
    requirements;
-   all required approvals are enforced and rejection stops the request;
-   access is provisioned and revoked through the mock IAM boundary;
-   the workflow recovers from worker crashes and uncertain IAM outcomes
    without duplicate grants;
-   expiration and retry behaviour can be tested using `FakeClock`;
-   audit events are append-only for runtime roles;
-   revocation lag is recorded and visible for every expired grant;
-   Copilot can retrieve and cite German and English policy documents;
-   Copilot uses only bounded, read-only tools and cannot bypass
    deterministic policy;
-   deterministic CI checks run without a paid LLM provider;
-   real-model quality results are reported separately and honestly;
-   the public demo has visible LIVE AI/MOCK MODE status, cost controls,
    shared-demo notice, and synthetic data.

## 9. Milestones and effort estimate

The following milestone estimates are the single source of truth. They
include the named backend and frontend deliverables; the planning range
uses the hard 125% cap for each milestone rather than an unexplained
extra buffer.

| Milestone | Scope and explicit deliverables | Base estimate |
|---|---|---:|
| M1 | First working vertical slice: demo login and identity basics; minimal domain model; final-shape `workflow_runs`, `workflow_steps`, and `jobs`; mock interpretation; deterministic policy; request form and request/status view; one approval path; mock provisioning; active grant; short expiration and revocation. | 25–30 h |
| M2 | Durable workflow and IAM boundary: separate mock IAM process/API and logical database; operation IDs and reconciliation; `SKIP LOCKED`, leases, heartbeats, fencing, retries, failure classes, idempotency; shared-clock strategy; approval TTL/cancellation; multi-approver dashboard/inbox; two-task manager/owner semantics; escalation routing; concurrency and recovery tests. | 45–50 h |
| M3 | Real AI interpretation: provider abstraction, real LLM provider, structured output, single-use 15-minute interpretation references, `interpretations` and shared `llm_usage` persistence, budget accounting, extraction evaluation; request review/confirmation UI and LIVE AI/MOCK MODE status. | 15–20 h |
| M4 | AskCess Copilot: German/English policy corpus, multilingual embeddings and pgvector retrieval, citations, bounded custom tool loop, tool-call audit persistence, generic MCP policy variant if retained, deterministic internal `explain_policy`, structured policy-decision response block, Copilot chat/citation UI, red-team tests, deterministic retrieval/citation checks, separate real-model evaluation. | 20–25 h |
| M5 | Security and operational hardening: authorization and separation-of-duties tests; failure injection; append-only audit permissions and reset procedure; audit view and read-only admin screens; identity switcher and shared-demo/reset banner; correlation IDs, basic tracing, revocation-lag metric and visibility. | 15–19 h |
| M6 | Product polish and deployment: integrate and polish all screens; three Playwright E2E scenarios; deterministic PR CI; public demo budgets/rate limits; deployment and resource sizing; documentation, architecture diagrams, README/CLAUDE.md spec pointers, demo video, and final accessibility/error-state polish. | 40 h |
| **Total base effort** |  | **160–184 h** |
| **Planning cap (sum of each milestone's 125% upper limit)** |  | **200–230 h** |

Each milestone's hard cap is 125% of its own base upper estimate. The
aggregate planning range of **200–230 hours** is calculated by applying
that cap to the milestone estimates. If a milestone reaches its cap,
reduce scope according to Section 10; do not extend the schedule or
silently borrow time from another milestone.

## 10. Schedule control and scope cuts

Each milestone has a hard upper limit of **125% of its base upper
estimate**. If a milestone reaches that limit, cut scope rather than
adding time or expanding the project. The cap is applied per milestone,
not as a single pooled buffer.

Cut order:

1.  Optional MCP adapter.
2.  Full OpenTelemetry instrumentation; retain correlation IDs,
    structured logs, and basic traces.
3.  n8n notifications and outbound webhooks.
4.  Reduce Playwright E2E from three scenarios to two; retain backend
    integration tests.

Do not cut:

-   M1: the first complete vertical slice.
-   M2: durable workflow, crash recovery, idempotency/reconciliation,
    and approval semantics.
-   M4's core Copilot evaluation and consistency/security checks.

Once M1 through M4 are complete, AskCess is already suitable to list as
a substantial portfolio project. Continue improving reliability,
security, and deployment afterward.

## 11. Decisions recorded

The following choices are settled and must be implemented as written:

1. If the same person is manager and resource owner, create two approval
   tasks and require two separate approval actions.
2. If an approver cannot be resolved, route to `ADMIN_ESCALATION`; if no
   administrator is available, deny with `NO_APPROVER_AVAILABLE`.
3. Demo reset drops and recreates the demo schema from migrations and
   reseeds it using the database owner role. It does not delete audit
   rows through the runtime role.
4. The public demo is shared, displays its reset cadence, and provides a
   demo identity switcher. No per-visitor sandbox is built.
5. Use pgvector in PostgreSQL with a small multilingual CPU embedding
   model. Precompute embeddings during build or explicit indexing.
6. Implement the bounded Copilot tool loop directly without an agent
   framework.
7. Include user-controlled `purpose` values and retrieved content in
   the Copilot prompt-injection red-team dataset.
8. Use a shared database-backed test clock only in test environments
   for cross-process E2E; use an injected in-process `FakeClock` for
   backend integration tests. Mock IAM does not own time-based expiry.
9. Render the policy decision as a backend-generated structured block;
   the LLM may provide surrounding prose but cannot author or alter the
   decision.

There are no unresolved product decisions in this section. Any new
implementation choice that changes these rules must be recorded as an
explicit spec revision or ADR before implementation.

## 12. Architecture and implementation principles

-   Prefer a working vertical slice over building infrastructure in
    isolation.
-   Keep business policy deterministic, explicit, and independently
    testable.
-   Keep AI outputs typed, validated, observable, and non-authoritative.
-   Make workflow state transitions transactional and recoverable.
-   Treat external side effects as uncertain until reconciled.
-   State guarantees precisely; do not claim global exactly-once
    execution or administrator-proof audit immutability.
-   Avoid framework complexity where a small explicit implementation
    better demonstrates understanding.
-   Keep the MVP focused on access requests. Do not generalize the
    workflow engine before the product path works.
