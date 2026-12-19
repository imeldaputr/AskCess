# AskCess agent instructions

## Scope and architecture

AskCess is a focused employee application for temporary access to internal resources, not a general-purpose workflow platform. The LLM interprets and proposes; deterministic backend policy authorizes, humans approve, and the workflow executes and audits. The LLM never selects approvers, grants, provisions, or revokes access. Require confirmation before creating a request and mandatory expiration for every grant. Keep Copilot grounded in cited policy documents and its application tools read-only.

Read [spec v1.0](docs/spec-v1.0.md) with the [v1.1 delta](docs/spec-v1.1.md); v1.1 takes precedence where it explicitly supersedes v1.0. Use [development progress](docs/progress.md) for verified status, agreed sequencing changes, and next tasks. Do not silently change the spec.

## Working together

- Default to human-led pair programming. Inspect the repository, then give concrete file-specific changes and snippets in coherent batches. Explain important trade-offs concisely. Do not edit application source unless explicitly delegated.
- Use existing FastAPI routers, Pydantic schemas, services, and SQLAlchemy models under `app/`. Alembic revisions live in `migration/versions/`; pytest fixtures and tests live in `tests/`. Avoid speculative abstractions and extra CRUD.
- Keep provider outputs untrusted: validate schemas, resolve against the catalog, and derive requester identity from the authenticated session. Keep external LLM/IAM calls outside database transactions. Do not enable provisioning before deterministic policy enforcement.

## Local development and safeguards

- Use Python 3.12 in the project virtualenv and native Homebrew PostgreSQL. Do not require Docker or install dependencies without discussing it first.
- Check Git status before edits and preserve existing changes. Do not commit, push, or run destructive Git commands without approval.
- Never print credentials or commit secrets. Verify effective connection targets before database operations. Keep development and test databases separate; refuse fixtures that could reach the development database. Ask before schema changes or destructive database operations. Use Alembic as the schema authority.
- Separate database-free unit tests from PostgreSQL integration and migration checks. Inspect fixtures before running them; collection is not execution. Test domain constraints and failure cases, and add synthetic extraction cases with AI changes. Keep real-model quality evaluation separate from deterministic CI.

## Documentation

Update [development progress](docs/progress.md) at meaningful milestones or on request. Distinguish implemented, runtime-verified, partial, and planned behavior. Review existing docs before edits; label roadmap features as planned. Use a lightweight ADR only for a significant decision or deviation.
