# Current State

Base version: `0.3.8`
Project version: `0.2.12`

Last verified: 2026-10-03 — changed-only Git quoted-path diff-context repair

## Implemented

- Repository-local KiNoTch Base v0.3.8 and Project Overlay
- CLI and MCP Surface declarations
- Structured setup and test commands mapped to the existing Python project
- Base setup installs the enabled MCP extra; `.kinotch/` is excluded from normal
  Project scans
- Existing jev-audit CLI, MCP, Audit Core, and optional Runtime bridge retained
- Existing Domain files remain at their original paths; no bulk move was performed
- Changed-only skip-only sets return a normal `unknown` report without a Jev call
- Profile, Git, provider-response, MCP scope, Runtime opt-in, coverage, and
  provenance boundaries are validated fail-closed
- Core/CLI/MCP total-work guardrails and changed-only diff context are enabled;
  missing provider token usage remains explicitly unreported with completeness
  and missing-batch metadata
- Total input guardrails include repeated question/profile instruction overhead;
  scanner snapshot accumulation stops early at file and content limits
- Changed-only Git scans do not walk unrelated repository trees to collect
  excluded-directory metadata
- Changed-only Git diff and diff-context commands disable both external diff
  helpers and textconv programs
- MCP custom profiles use the shared profile resolver, allowed-root boundary,
  and 256,000-byte size cap before profile contents are read
- Runtime opt-in without an installed or compatible Pilot dependency returns an
  explicit dependency error rather than silently using the direct path
- Reports distinguish requested/effective workers and record excluded ignored
  directories without enumerating their child files
- Git path enumeration uses NUL-delimited output for newline-safe filenames
- Git C-style quoted patch headers are decoded back to their exact repository-relative paths, so newline/tab/quote/backslash filenames retain bounded changed-only diff context
- CLI clean changed-only no-op does not require an API key because no Jev request
  is issued
- Changed-only audits can compare an explicit base commit to the checked-out current HEAD via `--base-ref`; reports preserve exact `git_base_sha` and `git_head_sha`, and equal base/head remains provider-free
- Changed-only diff context is trimmed when necessary so each file payload remains within the configured batch character limit after path/entry overhead; coverage reflects the actually retained diff context rather than the pre-trim size
- Coverage counts and the first total-character guard reuse the same single-pass snapshot aggregation; the independent batch/question-overhead guard remains unchanged (#32).
- Local CLI / Local STDIO MCP completed audits append a compact user-level `~/.jev-audit/history.jsonl` record through one shared post-audit observability path; audited source/diff/file paths, secrets, and raw provider responses are excluded
- Provider-backed Local audits run at most one fixed synthetic benchmark fixture per audit in round-robin order; clean changed-only no-op remains provider-call-free, rolling observations are capped at 10, and benchmark/history failure cannot alter the real AuditReport or exit semantics
- GitHub Actions use the Node 24 based `actions/checkout@v7` and
  `actions/setup-python@v7` releases

## Default state

- `cli`: `OVERRIDE` — existing CLI is authoritative
- `mcp`: `OVERRIDE` — existing MCP server is authoritative
- `ci-test`: `OVERRIDE` — existing test workflow is authoritative

## Known constraints

- The Base workflow is an additional common verification gate; the existing
  matrix workflow remains Project-owned.
- Optional `kinotch-runtime` installation is not part of the default setup and
  is provided through the source-only `requirements-pilot.txt` file.
- Runtime execution also requires explicit `JEV_AUDIT_RUNTIME=1` opt-in.
- Provider credentials and external API behavior remain outside the Base layer.

## Next work

1. Keep future Default changes explicit and preserve existing Project overrides.
2. Consider a later path migration only as a separate, reviewed Project task.

## Verification

- `knt doctor`
- `knt base-check`
- `knt setup`
- `knt verify`
- `python -m unittest discover -s tests -v` (138 tests; Windows skips the two
  real-filesystem newline-filename cases; platform-neutral quoted-path decoding remains covered)
