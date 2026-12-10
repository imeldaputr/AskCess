# AskCess — Technical Specification

**Version:** 1.0  
**Status:** Proposed technical baseline  
**Product type:** AI-assisted access request and approval application

---

## 1. Product Overview

### 1.1 Purpose

AccessFlow allows employees to request temporary access to internal resources using natural language.

The application interprets the request, validates the extracted information, evaluates deterministic access policies, coordinates required human approvals, and provisions access through a simulated Identity and Access Management (IAM) integration.

Every access grant has a mandatory expiration date. AccessFlow schedules its revocation and records the relevant actions in an audit history.

### 1.2 Core principle

The system follows four responsibilities:

1. **LLM interprets:** Extracts structured information from natural-language requests.
2. **Policy engine authorizes:** Determines whether the request is allowed and which approvals are required.
3. **Humans approve:** Authorized people review requests when required by policy.
4. **Workflow engine executes:** Performs approved operations, handles failures, and records execution history.

The LLM must never directly authorize, provision, or revoke access.

### 1.3 Main use case

An employee submits:

> I need read-only access to the financial reporting database for the annual audit. I need it until January 31, 2027.

AccessFlow:

1. Extracts the requested resource, permission, purpose, and expiration.
2. Validates the extracted information.
3. Asks the employee to confirm the interpreted request.
4. Evaluates the request against access policies.
5. Creates approval tasks for the required approvers.
6. Waits until all required approvals are completed.
7. Provisions access through the mock IAM system.
8. Schedules revocation for the expiration date.
9. Revokes access and marks the request as completed.

---

## 2. Scope

### 2.1 MVP features

- Predefined demo accounts and role-based authorization.
- Natural-language access request submission.
- LLM-based structured request interpretation.
- Mock and real LLM provider implementations.
- Resource and permission catalog.
- Employee confirmation of extracted information.
- Deterministic policy evaluation.
- Policy-based approval assignment.
- Approval and rejection interface.
- PostgreSQL-backed durable workflow engine.
- Separate background worker.
- Mock IAM provisioning and revocation.
- Mandatory access expiration.
- Retry-safe integration operations.
- Request history and audit events.
- Automated tests and CI pipeline.
- Docker-based local deployment.
- Public demo using synthetic data.

### 2.2 Out of scope

- Real corporate IAM integrations.
- Real employee identity verification.
- Slack or Microsoft Teams integration.
- General-purpose workflow builder.
- Multiple autonomous AI agents.
- Enterprise multi-tenancy.
- Production-grade identity federation.
- Complex policy languages.
- Actual access to corporate infrastructure.

---

## 3. User Roles and Authorization

### 3.1 Roles

| Role | Permissions |
|---|---|
| Employee | Submit requests, view own requests and grants |
| Manager | Review requests from assigned employees |
| Resource Owner | Review requests for owned resources |
| Administrator | Manage users, resources, permissions, and policies |
| Auditor | Read request histories, grants, and audit events |

A user may have multiple roles.

### 3.2 Demo authentication

The MVP uses predefined accounts instead of public registration.

The login screen provides selectable demo identities. Each identity corresponds to a seeded user record and its assigned roles.

Example accounts:

| Demo identity | Role |
|---|---|
| Alice | Employee |
| Bob | Manager |
| Carol | Resource Owner |
| Diana | Administrator |
| Eric | Auditor |

These are synthetic identities.

The backend must still authenticate each selected identity and enforce authorization. Selecting a different demo account must not be possible merely by changing a request parameter or modifying frontend state.

### 3.3 Session handling

Recommended implementation:

- Server-issued session.
- Secure, HTTP-only cookie.
- SameSite cookie configuration.
- CSRF protection for state-changing requests.
- Session expiration.
- Server-side session validation.

For the public demo, the demo login endpoint can issue a session for an allowed seeded account. It must not accept arbitrary user IDs.

This authentication implementation is explicitly a demo mechanism, not a production identity provider.

### 3.4 Authorization rules

- Employees can access only their own requests and grants.
- Managers can review requests from employees assigned to them.
- Resource owners can review requests for resources they own.
- Administrators can manage system configuration.
- Auditors can inspect historical records but cannot modify them.
- Users cannot approve their own requests.
- Only authorized approvers can submit approval decisions.
- Only the workflow execution layer can provision or revoke access.

Authorization must be enforced by backend services, not only frontend components.

---

## 4. Domain Model

### 4.1 Main entities

| Entity | Description |
|---|---|
| User | Application user |
| Role | Application role |
| UserRole | User-role relationship |
| Resource | System or resource that can be requested |
| ResourcePermission | Permission available for a resource |
| AccessRequest | Employee's access request |
| Policy | Configured authorization rule |
| PolicyDecision | Result of evaluating a request |
| Approval | Approval task assigned to an approver |
| WorkflowRun | Durable execution instance |
| WorkflowStep | Persisted workflow step |
| Job | Unit of background work |
| AccessGrant | Provisioned access |
| IntegrationOperation | External operation record |
| AuditEvent | Historical event |
| UserSession | Active demo session |

### 4.2 Relationships

- A User can submit many AccessRequests.
- A User can have multiple Roles.
- A User can manage other Users.
- A Resource has multiple ResourcePermissions.
- A Resource has one or more designated owners.
- An AccessRequest references one requester, one Resource, and one ResourcePermission.
- An AccessRequest has one primary WorkflowRun.
- A WorkflowRun contains multiple WorkflowSteps.
- A WorkflowStep can create one or more Jobs.
- An AccessRequest can have multiple Approvals.
- A successful provisioning operation creates an AccessGrant.
- An AccessGrant has a mandatory expiration timestamp.
- An AccessRequest and WorkflowRun can have multiple AuditEvents.

### 4.3 Database tables

#### `users`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| email | VARCHAR | Unique, not null |
| name | VARCHAR | Not null |
| manager_id | UUID | Nullable FK to users |
| is_active | BOOLEAN | Not null, default true |
| created_at | TIMESTAMPTZ | Not null |

#### `roles`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| name | VARCHAR | Unique, not null |

#### `user_roles`

| Column | Type | Constraints |
|---|---|---|
| user_id | UUID | FK to users |
| role_id | UUID | FK to roles |

Composite primary key: `(user_id, role_id)`.

#### `resources`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| name | VARCHAR | Unique, not null |
| description | TEXT | Not null |
| owner_id | UUID | FK to users |
| classification | VARCHAR | Not null |
| is_active | BOOLEAN | Not null |

Possible classifications: `LOW`, `INTERNAL`, `SENSITIVE`, `CRITICAL`.

#### `resource_permissions`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| resource_id | UUID | FK to resources |
| name | VARCHAR | Not null |
| description | TEXT | Not null |
| risk_level | VARCHAR | Not null |

Unique constraint: `(resource_id, name)`.

#### `access_requests`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| requester_id | UUID | FK to users |
| resource_id | UUID | FK to resources |
| permission_id | UUID | FK to resource_permissions |
| purpose | TEXT | Not null |
| requested_expires_at | TIMESTAMPTZ | Not null |
| status | VARCHAR | Not null |
| original_text | TEXT | Not null |
| created_at | TIMESTAMPTZ | Not null |
| updated_at | TIMESTAMPTZ | Not null |

The original text is retained for request history, subject to a sensible data-retention policy.

The requested expiration is mandatory. A request without a valid expiration cannot be confirmed.

#### `policy_decisions`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| request_id | UUID | FK to access_requests |
| policy_version | VARCHAR | Not null |
| outcome | VARCHAR | Not null |
| reason_codes | JSONB | Not null |
| explanation | TEXT | Not null |
| evaluated_at | TIMESTAMPTZ | Not null |

Possible outcomes: `ALLOW`, `REQUIRE_APPROVAL`, `DENY`.

#### `approvals`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| request_id | UUID | FK to access_requests |
| approver_id | UUID | FK to users |
| approval_type | VARCHAR | Not null |
| status | VARCHAR | Not null |
| comment | TEXT | Nullable |
| decided_at | TIMESTAMPTZ | Nullable |
| created_at | TIMESTAMPTZ | Not null |

Possible approval types: `MANAGER`, `RESOURCE_OWNER`.

Possible statuses: `PENDING`, `APPROVED`, `REJECTED`, `CANCELLED`.

Unique constraint: `(request_id, approver_id, approval_type)`.

#### `workflow_runs`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| request_id | UUID | Unique FK to access_requests |
| status | VARCHAR | Not null |
| current_step_key | VARCHAR | Nullable |
| created_at | TIMESTAMPTZ | Not null |
| updated_at | TIMESTAMPTZ | Not null |
| completed_at | TIMESTAMPTZ | Nullable |

Possible statuses: `RUNNABLE`, `RUNNING`, `WAITING`, `COMPLETED`, `FAILED`, `CANCELLED`.

#### `workflow_steps`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| run_id | UUID | FK to workflow_runs |
| step_key | VARCHAR | Not null |
| status | VARCHAR | Not null |
| attempt_count | INTEGER | Not null, default 0 |
| input_data | JSONB | Nullable |
| output_data | JSONB | Nullable |
| started_at | TIMESTAMPTZ | Nullable |
| completed_at | TIMESTAMPTZ | Nullable |
| created_at | TIMESTAMPTZ | Not null |

Possible statuses: `PENDING`, `RUNNING`, `WAITING`, `SUCCEEDED`, `FAILED`, `SKIPPED`.

Unique constraint: `(run_id, step_key)`.

#### `jobs`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| step_id | UUID | FK to workflow_steps |
| status | VARCHAR | Not null |
| available_at | TIMESTAMPTZ | Not null |
| lease_expires_at | TIMESTAMPTZ | Nullable |
| lease_token | UUID | Nullable |
| attempt_count | INTEGER | Not null, default 0 |
| max_attempts | INTEGER | Not null |
| last_error | TEXT | Nullable |
| created_at | TIMESTAMPTZ | Not null |
| updated_at | TIMESTAMPTZ | Not null |

Possible statuses: `PENDING`, `RUNNING`, `SUCCEEDED`, `RETRYABLE_FAILED`, `FAILED`, `CANCELLED`.

#### `access_grants`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| request_id | UUID | Unique FK to access_requests |
| user_id | UUID | FK to users |
| resource_id | UUID | FK to resources |
| permission_id | UUID | FK to resource_permissions |
| expires_at | TIMESTAMPTZ | Not null |
| status | VARCHAR | Not null |
| provisioned_at | TIMESTAMPTZ | Nullable |
| revoked_at | TIMESTAMPTZ | Nullable |

Possible statuses: `ACTIVE`, `REVOCATION_PENDING`, `REVOKED`, `REVOCATION_FAILED`.

#### `integration_operations`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| operation_key | VARCHAR | Unique, not null |
| operation_type | VARCHAR | Not null |
| status | VARCHAR | Not null |
| external_reference | VARCHAR | Nullable |
| request_payload | JSONB | Not null |
| result_payload | JSONB | Nullable |
| created_at | TIMESTAMPTZ | Not null |
| updated_at | TIMESTAMPTZ | Not null |

Possible statuses: `PENDING`, `IN_PROGRESS`, `SUCCEEDED`, `FAILED`, `UNKNOWN`.

#### `audit_events`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| request_id | UUID | Nullable FK to access_requests |
| workflow_run_id | UUID | Nullable FK to workflow_runs |
| actor_id | UUID | Nullable FK to users |
| event_type | VARCHAR | Not null |
| payload | JSONB | Not null |
| correlation_id | UUID | Not null |
| created_at | TIMESTAMPTZ | Not null |

Audit events are insert-only through the application. No normal application endpoint may update or delete them.

#### `user_sessions`

| Column | Type | Constraints |
|---|---|---|
| id | UUID | Primary key |
| user_id | UUID | FK to users |
| token_hash | VARCHAR | Unique, not null |
| expires_at | TIMESTAMPTZ | Not null |
| created_at | TIMESTAMPTZ | Not null |

Store a hash of the session token rather than the raw token.

### 4.4 Important database indexes

- `jobs(status, available_at)`
- `jobs(status, lease_expires_at)`
- `access_requests(requester_id, created_at)`
- `access_requests(status, created_at)`
- `approvals(approver_id, status)`
- `access_grants(status, expires_at)`
- `audit_events(request_id, created_at)`
- `workflow_steps(run_id, status)`

Use foreign keys and database constraints wherever possible. Application validation alone is insufficient for critical integrity rules.

---

## 5. Access Request Processing

### 5.1 Request interpretation

The employee enters natural-language text.

The interpretation service sends the text to the configured provider and expects structured output.

Example schema:

```json
{
  "resource_name": "financial_reporting_database",
  "permission_name": "read_only",
  "purpose": "annual audit",
  "requested_expiration": "2027-01-31",
  "clarification_needed": false,
  "clarification_question": null
}
```

The actual Pydantic model should define strict types, required fields, length limits, and allowed values.

### 5.2 Validation

After interpretation:

1. Resolve the resource against the resource catalog.
2. Resolve the permission against the selected resource.
3. Validate that the resource is active.
4. Validate that the permission is available.
5. Parse the expiration date.
6. Validate that the expiration is in the future.
7. Validate the maximum permitted duration.
8. Determine whether clarification is required.

The LLM must not supply the requester identity. The authenticated session provides that identity.

If information is missing or ambiguous, the employee must correct or clarify it before confirmation.

### 5.3 Employee confirmation

The frontend displays:

- Resource.
- Permission.
- Purpose.
- Expiration date.
- Any interpretation warnings.

The employee confirms the extracted information before an AccessRequest is created.

The backend revalidates the submitted values. It must not trust the original LLM output or frontend validation.

### 5.4 Request status

Suggested request statuses:

- `DRAFT`
- `AWAITING_CONFIRMATION`
- `PENDING_POLICY`
- `AWAITING_APPROVAL`
- `READY_TO_PROVISION`
- `PROVISIONING`
- `PROVISIONING_FAILED`
- `ACTIVE`
- `REVOCATION_PENDING`
- `REVOCATION_FAILED`
- `DENIED`
- `REJECTED`
- `COMPLETED`
- `CANCELLED`

The request status represents the business state. Workflow-run and job statuses represent execution state. They must not be treated as interchangeable.

---

## 6. Deterministic Policy Engine

### 6.1 Responsibility

The policy engine evaluates a confirmed request and determines:

- Whether the request is allowed.
- Whether it must be denied.
- Which approval types are required.
- Which users are eligible to approve.
- Whether the requested expiration is valid.

### 6.2 Policy evaluation input

The policy engine receives a trusted internal object containing:

- Requester ID.
- Requester roles and manager relationship.
- Resource ID and classification.
- Resource owner ID.
- Permission ID and risk level.
- Purpose.
- Requested expiration.
- Current policy configuration and version.

It must not accept authorization decisions from the LLM.

### 6.3 Example policy rules

| Condition | Result |
|---|---|
| Resource is inactive | DENY |
| Permission does not belong to resource | DENY |
| Expiration is in the past | DENY |
| Expiration exceeds maximum duration | DENY or request correction |
| Low-risk access on an eligible resource | ALLOW, if explicitly configured |
| Sensitive resource | Require manager and resource-owner approval |
| Critical permission | Require designated higher-level approvals |
| Requester is a required approver | Exclude requester and resolve an alternate approver |
| No valid approver can be assigned | DENY or escalate for administrator intervention |

### 6.4 Policy output

```python
class PolicyDecision:
    outcome: Literal[
        "ALLOW",
        "REQUIRE_APPROVAL",
        "DENY"
    ]
    required_approval_types: list[str]
    required_approver_ids: list[str]
    reason_codes: list[str]
    explanation: str
    policy_version: str
```

`required_approver_ids` must be resolved from trusted application data.

The policy engine should be deterministic: the same trusted input and policy version should produce the same decision.

### 6.5 Multiple approvals

The policy engine determines the required approval types.

For example:

```text
Sensitive resource:
    MANAGER
    RESOURCE_OWNER
```

Both approval types are required in this example.

The approval service creates one task for each resolved approver. A workflow resumes only after all required approval tasks are approved.

If any required approval is rejected, the request becomes `REJECTED`.

If an approver is unavailable or cannot be resolved, the request must not silently skip that approval.

### 6.6 Policy versioning

Every evaluation records the policy version used.

For the MVP, policy changes apply to new evaluations. An existing request retains its recorded decision unless an explicit re-evaluation is triggered.

Any re-evaluation must create a new PolicyDecision record rather than overwriting the old decision.

---

## 7. Custom Workflow Engine

### 7.1 Design

Implement a PostgreSQL-backed workflow engine with explicit persisted steps and transitions.

The workflow engine is an internal backend module. It is not a separate microservice.

The API creates and resumes workflows. A separate worker process executes asynchronous jobs.

### 7.2 Workflow steps

| Step key | Responsibility |
|---|---|
| `EVALUATE_POLICY` | Evaluate the confirmed request |
| `CREATE_APPROVALS` | Create required approval records |
| `WAIT_FOR_APPROVALS` | Pause until required decisions exist |
| `PROVISION_ACCESS` | Provision approved access |
| `SCHEDULE_REVOCATION` | Schedule revocation for expiration |
| `WAIT_FOR_EXPIRATION` | Wait until the grant expires |
| `REVOKE_ACCESS` | Revoke the grant |
| `COMPLETE` | Finalize the workflow |

Interpretation and employee confirmation happen before the workflow starts. This avoids creating durable execution records for unconfirmed drafts.

### 7.3 Workflow transitions

```text
START
  |
  v
EVALUATE_POLICY
  |
  +-- DENY ----------------------> COMPLETE
  |
  +-- ALLOW ---------------------> PROVISION_ACCESS
  |
  +-- REQUIRE_APPROVAL ---------> CREATE_APPROVALS
                                      |
                                      v
                               WAIT_FOR_APPROVALS
                                      |
                       +--------------+--------------+
                       |                             |
                    REJECTED                       APPROVED
                       |                             |
                       v                             v
                    COMPLETE                 PROVISION_ACCESS
                                                     |
                                                     v
                                             SCHEDULE_REVOCATION
                                                     |
                                                     v
                                             WAIT_FOR_EXPIRATION
                                                     |
                                                     v
                                              REVOKE_ACCESS
                                                     |
                                                     v
                                                  COMPLETE
```

A policy decision that requires no approval may proceed directly to provisioning.

### 7.4 Waiting behavior

Waiting must not occupy a worker process.

For approvals:

- Mark the step as `WAITING`.
- Mark the workflow run as `WAITING`.
- Stop processing the current job.
- Resume through a new job after approval decisions are persisted.

For expiration:

- Store the expiration timestamp.
- Schedule a future job with `available_at = expires_at`.
- Keep the workflow in `WAITING`.
- Let the worker claim the job when it becomes available.

### 7.5 Job claiming

Workers claim available jobs using a short database transaction.

Conceptual query:

```sql
SELECT id
FROM jobs
WHERE status IN ('PENDING', 'RETRYABLE_FAILED')
  AND available_at <= NOW()
ORDER BY available_at
FOR UPDATE SKIP LOCKED
LIMIT 1;
```

Within the same transaction:

1. Assign a unique lease token.
2. Set the job status to `RUNNING`.
3. Set `lease_expires_at`.
4. Increment the attempt count.
5. Update the associated workflow step and run as appropriate.
6. Commit.

The worker executes the job outside the database transaction.

### 7.6 Lease recovery

If a worker crashes, the job's lease eventually expires.

A recovery process finds expired leases and makes eligible jobs claimable again.

A worker must verify that its lease token is still current before committing the result. This prevents an old worker from overwriting the result of a newer worker after its lease has expired.

Long-running jobs should renew their leases using a heartbeat.

### 7.7 Retry strategy

Use exponential backoff with a maximum delay and a maximum number of attempts.

Example:

```text
Attempt 1: immediate
Attempt 2: 5 seconds
Attempt 3: 15 seconds
Attempt 4: 45 seconds
Attempt 5: terminal failure
```

Add jitter to avoid synchronized retries.

Classify failures:

- Transient: timeout, temporary unavailability, rate limit.
- Permanent: invalid resource, invalid permission, prohibited operation.
- Uncertain: external operation may have succeeded but the response was lost.

Transient failures may be retried.

Permanent failures should become terminal without repeated attempts.

Uncertain outcomes require reconciliation before another side effect is attempted.

### 7.8 Idempotency

Each external operation receives a stable operation ID.

Example:

```text
accessflow:{request_id}:provision
accessflow:{grant_id}:revoke
```

The mock IAM integration maintains a unique operation record.

Repeated calls using the same operation ID return the original result rather than creating duplicate grants.

The database also enforces a unique operation key.

The system targets effectively-once behavior where the integration supports idempotency. It must not claim universal exactly-once execution across PostgreSQL and external systems.

### 7.9 Transaction boundaries

Never hold a database transaction open while calling an LLM or external IAM service.

Use the following pattern:

1. Read and validate state in a transaction.
2. Persist an operation record and commit.
3. Call the provider outside the transaction.
4. Reconcile the provider result.
5. Persist the operation result and next workflow state in a new transaction.

If a process crashes between steps 3 and 5, the integration operation remains available for reconciliation.

### 7.10 State transition enforcement

All workflow transitions must go through a centralized transition function.

For example:

```python
transition(
    run_id=run_id,
    expected_status="WAITING",
    new_status="RUNNABLE"
)
```

The function must verify that the transition is allowed and that the expected current state still matches.

Use conditional updates or row locking to prevent concurrent transitions from producing inconsistent state.

---

## 8. Approval Service

### 8.1 Responsibilities

- Create approval tasks.
- Resolve authorized approvers.
- List approvals for the current user.
- Validate approval decisions.
- Persist decisions.
- Resume workflows when all required approvals are complete.

### 8.2 Approval decision flow

1. Authenticate the user.
2. Load the approval record.
3. Verify that the user is the assigned approver.
4. Verify that the approval is still pending.
5. Verify that the request has not been cancelled or rejected.
6. Verify that the user is not the requester.
7. Persist the decision and audit event in one transaction.
8. Check whether all required approvals are complete.
9. If all are approved, schedule workflow resumption.
10. If any is rejected, transition the request to `REJECTED`.

Approval decisions must be immutable through normal application operations.

An incorrect decision should require an explicit administrative correction workflow, with a corresponding audit event, rather than editing the historical record.

### 8.3 Concurrency

Approval submission must use row-level locking or conditional updates.

Two simultaneous approval submissions must not produce conflicting outcomes.

A repeated submission should return an appropriate conflict response rather than silently creating another decision.

---

## 9. Mock IAM Integration

### 9.1 Interface

```python
class IAMProvider:
    async def check_access(
        self,
        user_id,
        resource_id,
        permission_id
    ):
        ...

    async def provision_access(
        self,
        operation_id,
        user_id,
        resource_id,
        permission_id
    ):
        ...

    async def revoke_access(
        self,
        operation_id,
        grant_id
    ):
        ...

    async def get_grant(self, grant_id):
        ...
```

### 9.2 Mock implementation

The mock IAM system maintains simulated access grants and operation records.

It should support:

- Successful provisioning.
- Successful revocation.
- Duplicate operation requests.
- Already-existing grants.
- Invalid resource and permission combinations.
- Temporary failures.
- Timeouts.
- Uncertain operation outcomes.
- Failed revocation.

Failure scenarios should be controllable in test environments.

### 9.3 Integration boundary

The workflow engine must depend on the IAMProvider interface rather than the mock implementation.

This makes it possible to add another provider later without changing workflow logic.

The backend remains responsible for authorization. The mock IAM system does not decide whether a user is allowed to request access.

---

## 10. Mandatory Access Expiration

### 10.1 Rule

Every confirmed request must have a valid expiration date.

Permanent access grants are not supported in the MVP.

### 10.2 Validation

- Expiration must be in the future.
- Expiration must not exceed the maximum duration defined by policy.
- Expiration must be stored as a UTC timestamp.
- The system must handle date-only input consistently using the configured timezone rule.
- The displayed expiration must be clear to the user.

For date-only requests, use a documented convention. A reasonable MVP convention is to treat the requested date as inclusive and revoke at the start of the following day in the configured business timezone, converting that instant to UTC.

The UI must make this convention clear.

### 10.3 Revocation

After provisioning:

1. Create an AccessGrant.
2. Persist its expiration timestamp.
3. Schedule a revocation job.
4. Wait until the scheduled time.
5. Call the IAM provider's revoke operation.
6. Confirm the result.
7. Mark the grant as `REVOKED`.
8. Mark the request and workflow as completed.
9. Record the corresponding audit events.

If revocation fails, the system must retry according to the retry policy and expose the failure to administrators.

A failed revocation must never be displayed as successful.

---

## 11. AI Interpretation Service

### 11.1 Provider abstraction

```python
class RequestInterpreter:
    async def interpret(self, text: str):
        ...
```

Implement:

- `MockRequestInterpreter`
- `LLMRequestInterpreter`

The mock provider returns deterministic results for known test cases.

The real provider uses a configured LLM API and structured output validation.

### 11.2 Provider selection

Configuration:

```text
AI_PROVIDER=mock
```

Supported values:

```text
mock
llm
```

The application defaults to `mock`.

If the real provider is unavailable or its credentials are missing, the application should show a clear error or use an explicitly configured fallback.

It must not silently pretend that a real model produced a result when the mock provider was used.

### 11.3 AI failure handling

Handle:

- Provider timeout.
- Rate limit.
- Invalid structured output.
- Missing fields.
- Unsupported resource.
- Ambiguous request.
- Provider authentication failure.

The interpretation service should not create a request or trigger a workflow when interpretation fails.

### 11.4 Security

Treat natural-language input and model output as untrusted.

Validate all model output before using it.

Prompt-injection text must not change system policies or grant the model access to privileged operations.

---

## 12. API Specification

Base path: `/api/v1`

### 12.1 Authentication

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/auth/demo-login` | Start a session for a seeded demo account |
| POST | `/auth/logout` | End the current session |
| GET | `/auth/me` | Return the authenticated user and roles |

### 12.2 Request interpretation and management

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/requests/interpret` | Interpret natural-language input |
| POST | `/requests` | Create a confirmed request |
| GET | `/requests` | List requests visible to the user |
| GET | `/requests/{id}` | View request details |
| GET | `/requests/{id}/history` | View request history |
| POST | `/requests/{id}/cancel` | Cancel an eligible request |

### 12.3 Approvals

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/approvals` | List approvals assigned to the user |
| GET | `/approvals/{id}` | View approval details |
| POST | `/approvals/{id}/decision` | Approve or reject |

### 12.4 Resources and grants

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/resources` | List active resources |
| GET | `/resources/{id}` | View resource details |
| GET | `/grants` | List grants visible to the user |
| GET | `/grants/{id}` | View grant details |

### 12.5 Administration

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/admin/users` | List users |
| GET | `/admin/resources` | Manage resources |
| POST | `/admin/resources` | Create resource |
| PATCH | `/admin/resources/{id}` | Update resource |
| GET | `/admin/policies` | List policies |
| POST | `/admin/policies` | Create or update policy configuration |
| GET | `/admin/audit-events` | Search audit history |

Administrative routes require explicit administrator authorization.

### 12.6 Interpretation request

```http
POST /api/v1/requests/interpret
Content-Type: application/json
```

```json
{
  "text": "I need read-only access to the financial reporting database for the annual audit until January 31, 2027."
}
```

Example response:

```json
{
  "interpretation_id": "uuid",
  "resource": {
    "id": "uuid",
    "name": "financial_reporting_database"
  },
  "permission": {
    "id": "uuid",
    "name": "read_only"
  },
  "purpose": "annual audit",
  "requested_expires_at": "2027-01-31",
  "clarification_needed": false,
  "warnings": []
}
```

The interpretation endpoint does not create an AccessRequest.

### 12.7 Create request

```http
POST /api/v1/requests
```

```json
{
  "interpretation_id": "uuid",
  "resource_id": "uuid",
  "permission_id": "uuid",
  "purpose": "annual audit",
  "requested_expires_at": "2027-01-31"
}
```

The backend must revalidate all submitted values and associate the request with the authenticated user.

### 12.8 Approval decision

```http
POST /api/v1/approvals/{id}/decision
```

```json
{
  "decision": "APPROVED",
  "comment": "Required for the annual audit."
}
```

Possible decisions: `APPROVED`, `REJECTED`.

### 12.9 API conventions

- Use UUIDs for public resource identifiers.
- Use ISO 8601 date/time representations.
- Return consistent error response structures.
- Validate all input with Pydantic.
- Apply pagination to list endpoints.
- Use appropriate HTTP status codes.
- Avoid exposing internal database and stack-trace details.

For state conflicts, return HTTP 409.

For unauthorized actions, return HTTP 403 or HTTP 404 where resource existence should not be disclosed.

---

## 13. Audit Logging

### 13.1 Events

Examples:

```text
DEMO_SESSION_CREATED
REQUEST_INTERPRETED
REQUEST_CREATED
REQUEST_CONFIRMED
POLICY_EVALUATED
APPROVAL_REQUESTED
APPROVAL_GRANTED
APPROVAL_REJECTED
WORKFLOW_RESUMED
PROVISIONING_STARTED
ACCESS_PROVISIONED
PROVISIONING_FAILED
REVOCATION_SCHEDULED
ACCESS_REVOCATION_STARTED
ACCESS_REVOKED
REVOCATION_FAILED
REQUEST_CANCELLED
```

### 13.2 Event structure

```json
{
  "id": "uuid",
  "request_id": "uuid",
  "workflow_run_id": "uuid",
  "actor_id": "uuid",
  "event_type": "ACCESS_PROVISIONED",
  "correlation_id": "uuid",
  "created_at": "2027-01-10T12:00:00Z",
  "payload": {
    "resource_id": "uuid",
    "permission_id": "uuid",
    "grant_id": "uuid"
  }
}
```

### 13.3 Requirements

- Audit events are append-only through application interfaces.
- Important business state changes and their audit events are committed in the same transaction.
- Events include actor, timestamp, and correlation information where available.
- Sensitive information must not be included unnecessarily.
- Audit history is readable by authorized auditors and administrators.
- Event records must not be silently overwritten.

For the MVP, application-level append-only behavior is sufficient. Cryptographic tamper-evident logging can be considered later.

---

## 14. Observability

Use OpenTelemetry to instrument:

- API requests.
- Database operations.
- Workflow execution.
- Worker job processing.
- LLM calls.
- Policy evaluations.
- IAM integration operations.

Use a correlation ID to connect the request, workflow run, worker execution, and integration operation.

Useful metrics:

- Number of submitted requests.
- Approval waiting time.
- Provisioning success rate.
- Provisioning retry count.
- Revocation success rate.
- Job queue depth.
- Expired worker leases.
- LLM interpretation latency.
- LLM interpretation failures.
- Number of requests denied by policy.

Sensitive request text and credentials should not be emitted as trace attributes.

---

## 15. Frontend Specification

### 15.1 Employee dashboard

Display:

- Submitted requests.
- Request status.
- Pending actions.
- Active grants.
- Expiration dates.

### 15.2 New request

Provide:

- Natural-language input.
- Interpretation loading and error states.
- Extracted request details.
- Validation warnings.
- Confirmation action.

### 15.3 Request details

Display:

- Request information.
- Current status.
- Policy decision and explanation.
- Required approvals.
- Workflow timeline.
- Active grant information, if provisioned.

### 15.4 Approval dashboard

Display:

- Assigned approval tasks.
- Requester and purpose.
- Resource and permission.
- Expiration.
- Policy explanation.
- Approve and reject actions.
- Optional comment.

### 15.5 Administration

Display:

- Synthetic users.
- Resource catalog.
- Resource permissions.
- Policy configuration.
- Audit history.

### 15.6 User experience requirements

- Every status must have a clear human-readable explanation.
- Loading, error, and empty states must be implemented.
- Approval actions must require confirmation.
- The interface must distinguish pending provisioning from successfully provisioned access.
- Revocation failures must be visible to administrators.

---

## 16. Testing Strategy

### 16.1 Unit tests

Test:

- Pydantic schemas.
- Resource and permission validation.
- Policy rules.
- Approval assignment.
- State transition validation.
- Expiration calculations.
- Retry delay calculations.
- Idempotency-key generation.

### 16.2 Integration tests

Test:

- API and PostgreSQL interactions.
- Database constraints.
- Approval transactions.
- Worker job claiming.
- Mock IAM operations.
- Workflow resumption.
- Revocation scheduling.

### 16.3 Workflow reliability tests

Required scenarios:

1. Worker crashes after claiming a job.
2. Worker lease expires.
3. Two workers attempt to claim jobs concurrently.
4. Provisioning succeeds but the worker crashes before saving the result.
5. The same provisioning operation is retried.
6. IAM times out after performing the operation.
7. Approval is submitted twice.
8. Two approvals are submitted concurrently.
9. Application restarts while approval is pending.
10. Application restarts while a grant is waiting for expiration.
11. Revocation fails and is retried.
12. A request is cancelled while still eligible for cancellation.

### 16.4 Security tests

- Employee cannot read another employee's request.
- Employee cannot approve a request.
- Manager cannot approve requests outside their authorization scope.
- Resource owner cannot approve unrelated resources.
- Requester cannot approve their own request.
- Auditor cannot modify records.
- Frontend role manipulation cannot bypass backend authorization.
- LLM output cannot create an unauthorized grant.
- Expired sessions cannot access protected endpoints.

### 16.5 AI evaluation

Create a fixed evaluation dataset containing:

- Clear requests.
- Ambiguous requests.
- Missing expiration dates.
- Invalid resources.
- Unsupported permissions.
- Conflicting information.
- Prompt-injection attempts.
- Excessive privilege requests.

Measure:

- Field extraction accuracy.
- Structured-output validity.
- Clarification accuracy.
- Invalid-resource detection.
- Interpretation latency.
- Estimated cost per request.

The security test must verify that even malicious or incorrect LLM output cannot bypass deterministic backend authorization.

### 16.6 End-to-end tests

At minimum, test:

- Successful request and provisioning.
- Request requiring multiple approvals.
- Rejected request.
- Denied request.
- Provisioning failure and recovery.
- Successful expiration and revocation.
- Revocation failure and recovery.

---

## 17. Deployment and Infrastructure

### 17.1 Local development

Use Docker Compose with:

- PostgreSQL.
- FastAPI API.
- Background worker.
- Next.js frontend.
- Optional local tracing backend.

The API and worker use the same application codebase but run as separate processes.

### 17.2 Configuration

Use environment variables for:

```text
DATABASE_URL
SESSION_SECRET
AI_PROVIDER
LLM_API_KEY
LLM_MODEL
WORKER_CONCURRENCY
JOB_LEASE_SECONDS
JOB_MAX_ATTEMPTS
LOG_LEVEL
OTEL_EXPORTER_OTLP_ENDPOINT
```

Secrets must not be committed to Git.

Provide a `.env.example` with safe placeholders.

### 17.3 Public demo

- Use synthetic users and resources.
- Provide predefined demo identities.
- Disable unrestricted registration.
- Apply rate limits.
- Default to the mock LLM provider.
- Provide optional real LLM configuration for local use.
- Use a resettable dataset.
- Avoid storing sensitive user-submitted information unnecessarily.

Deployment provider selection should be finalized after checking current free-tier limits and whether the chosen provider supports a persistent database and background worker.

---

## 18. Repository Structure

```text
accessflow/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   ├── auth/
│   │   ├── domain/
│   │   ├── services/
│   │   │   ├── interpretation/
│   │   │   ├── policies/
│   │   │   ├── approvals/
│   │   │   └── iam/
│   │   ├── workflow/
│   │   ├── audit/
│   │   ├── database/
│   │   └── main.py
│   ├── worker/
│   ├── tests/
│   ├── migrations/
│   └── pyproject.toml
├── frontend/
│   ├── app/
│   ├── components/
│   ├── features/
│   └── package.json
├── evals/
│   ├── datasets/
│   ├── test_interpretation.py
│   └── test_security.py
├── docs/
│   ├── architecture.md
│   ├── data-model.md
│   ├── workflow-engine.md
│   ├── threat-model.md
│   └── decisions/
├── docker-compose.yml
├── .github/
│   └── workflows/
└── README.md
```

---

## 19. Development Milestones

| Milestone | Scope | Estimate |
|---|---|---:|
| 1. Foundation | Requirements, architecture, schema, repository, CI | 10–15 h |
| 2. Backend foundation | Authentication, RBAC, resources, request APIs | 20–25 h |
| 3. Workflow engine | Persisted steps, jobs, leases, retries, recovery | 25–35 h |
| 4. AI and policies | Structured extraction, providers, policy engine | 15–20 h |
| 5. Approvals and IAM | Approval UI, mock IAM, provisioning, revocation | 15–20 h |
| 6. Reliability and security | Failure tests, authorization tests, evaluations, tracing | 20–25 h |
| 7. Deployment and polish | Public demo, documentation, screenshots, demo video | 15–20 h |

**Estimated total: 120–160 hours.**

The estimate assumes a deliberately limited MVP and no real IAM integration.

---

## 20. MVP Acceptance Criteria

The MVP is considered complete when all of the following are true:

### Product
- [ ] A user can log in using a predefined demo account.
- [ ] An employee can submit a natural-language request.
- [ ] The system extracts and validates structured request information.
- [ ] The employee can review and confirm the request.
- [ ] Every confirmed request has a valid expiration date.
- [ ] The policy engine can allow, deny, or require approvals.
- [ ] Required approvers are resolved using application data.
- [ ] Approvers can approve or reject requests.
- [ ] Approved requests are provisioned through mock IAM.
- [ ] Access is revoked after expiration.
- [ ] Users can inspect request status and history.

### Reliability
- [ ] Workflow state survives application restarts.
- [ ] Worker crashes are recovered through leases.
- [ ] Duplicate provisioning operations do not create duplicate grants.
- [ ] Uncertain integration outcomes are reconciled.
- [ ] Approval decisions cannot be duplicated or overwritten.
- [ ] Failed revocations remain visible and retryable.

### Security
- [ ] Backend RBAC is enforced.
- [ ] Users cannot access unauthorized requests.
- [ ] Self-approval is prevented.
- [ ] LLM output cannot authorize or provision access.
- [ ] Audit events are recorded for significant actions.

### Engineering
- [ ] Unit and integration tests run in CI.
- [ ] Workflow recovery scenarios are tested.
- [ ] AI evaluation can run without a paid provider.
- [ ] API and worker traces can be correlated.
- [ ] Local setup works through Docker Compose.
- [ ] Public demo uses synthetic data only.

---

## 21. Future Extensions

These are deliberately excluded from the MVP:

1. Real IAM provider integration.
2. Email notifications.
3. Slack or Microsoft Teams approvals.
4. Additional business workflows such as employee onboarding.
5. Policy-as-code integration.
6. Multi-tenant support.
7. MCP-based integration tools.
8. Cryptographically tamper-evident audit logs.
9. Workflow engine comparison with Temporal.
10. Advanced approval delegation and escalation.

The architecture should make these additions possible, but the MVP should not implement abstractions solely for hypothetical future requirements.

---

## 22. Architectural Decision Summary

| Decision | Choice | Rationale |
|---|---|---|
| Application architecture | Modular monolith | Clear boundaries without microservice overhead |
| Frontend | Next.js and TypeScript | Modern web application experience |
| Backend | FastAPI | Python ecosystem and practical API development |
| Database | PostgreSQL | Transactions, constraints, and row-level locking |
| ORM | SQLAlchemy | Maintainable database access |
| Workflow engine | Custom PostgreSQL-backed engine | Demonstrates durable execution and recovery |
| Workflow model | Explicit persisted steps | Easier to inspect, test, and debug |
| Background execution | Separate worker | Keeps long-running operations out of HTTP requests |
| AI | Hybrid provider abstraction | Reproducible demo and optional real LLM |
| Authorization | Deterministic Python policy engine | Explicit and testable authorization decisions |
| IAM | Mock adapter | Demonstrates realistic integration behavior safely |
| Authentication | Predefined demo identities | Keeps the public demo simple |
| Expiration | Mandatory | Prevents indefinite grants in the MVP |
| Testing | pytest and Playwright | Backend reliability and complete user journeys |
| Observability | OpenTelemetry | Traceability across API, worker, AI, and integrations |
| Deployment | Docker Compose plus free-tier hosting | Reproducible and cost-conscious |

**Final architectural principle:** AccessFlow should be a reliable access-management application with an AI-assisted request interface, not an AI agent that happens to manage access.