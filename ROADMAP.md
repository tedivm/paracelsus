# Paracelsus Roadmap

_Last reviewed: 2026-12-21 against `main` (`07ada7a`)_

## Policy and release strategy

- **No longer accepting third-party PRs.** Existing third-party PRs will be closed and useful ideas reimplemented internally.
- **Bug fixes ship first.** Correctness fixes are bundled into a bug-fix release before feature work starts.
- **Features second.** Features should be additive and backward compatible.
- **Compatibility guardrail.** If a feature requires a breaking change, make sure the bug-fix release ships before starting that work.

## New features

- [ ] **#31 — Support SQLAlchemy Core `MetaData` targets**
  - **Idea:** Allow `graph` / `inject` targets such as `module:metadata` to point directly at a `MetaData` instance (also solves `SQLModel.metadata` workarounds).
  - **Approach:** Use the resolved target directly when it is a `MetaData` instance; otherwise preserve the existing `.metadata` lookup. Update CLI help, README, and tests.
  - **Compatibility:** Additive and backward compatible. Small, low-risk first feature.
  - **Note:** Reimplement internally using the approach from third-party PR #59.

- [ ] **#49 — Support globbing syntax for `--import-module`**
  - **Idea:** Support patterns like `src.domains.*.models:*` so models distributed across packages can be imported without listing every module.
  - **Approach:** Implement focused module discovery rooted at the current directory/`--python-dir`, supporting `*`, `?`, and `**` with standard matching, plus wildcard `:*` handling. Keep existing non-glob module behavior unchanged.
  - **Compatibility:** Additive for `--import-module`. Do not adopt PR #55's table renaming, base-class glob merging, or `exec`-based imports.
  - **Note:** Replace third-party PR #55 with this focused implementation.

- [ ] **#22 — Allow calling `inject` / `graph` directly without Typer**
  - **Idea:** Provide a usable programmatic API instead of requiring callers to go through Typer command wrappers.
  - **Approach:** Expose real programmatic functions with plain Python defaults. Prefer an additive API layer over changing existing CLI wrapper signatures in place.
  - **Tests:** Exercise `inject` and graph generation directly from Python.
  - **Compatibility:** Additive if designed as a separate API layer; potential breaking risk if existing command signatures are changed. If breaking changes are unavoidable, ensure the Phase 1 bug-fix release ships first.

- [ ] **#56 — Add DBML output support**
  - **Idea:** Add a new `dbml` output format to bridge SQLAlchemy models to DBML tools such as dbdiagram.io/dbdocs.io.
  - **Approach:** Do a small design pass first (types, tables, relationships, enums, constraints, comments) and implement as a new `--format dbml` transformer.
  - **Compatibility:** Additive if kept to a new format value. Largest feature; schedule after #31, #49, and #22.

## Open PR disposition

- **PR #59 — Support SQLAlchemy Core `MetaData` targets**
  - Small (`6` files, `+97/-7`), clean, additive, and includes tests/docs.
  - **Disposition:** Close under the no-third-party-PRs policy and reimplement the idea internally under #31.

- **PR #55 — Glob pattern support**
  - Large (`82` files, `+1,467/-43`, `22` commits, mostly fixture assets) with significant design and correctness concerns.
  - Concerns:
    - Docs claim `?`, `[abc]`, `[a-z]`, and `[!a]` support, but the `Pattern` validation regex only accepts alphanumeric, `_`, and `*`, rejecting those patterns.
    - Base-class glob search only matches files named `base.py` or ending in `base.py`.
    - Metadata merging prefixes every table with the first module path segment whenever multiple base classes match, even without conflicts, renaming normal tables in output.
    - Reintroduces `exec`, adds a custom validation framework, and refactors metadata/serialization APIs unnecessarily.
  - **Disposition:** Close and implement a focused `--import-module` glob feature internally under #49.

## Compatibility summary

| Item | Type | Output change | API/config change |
| --- | --- | --- | --- |
| #31 Core `MetaData` targets | Feature | None | Additive target support |
| #49 `--import-module` globs | Feature | None | Additive pattern support |
| #22 Programmatic API | Feature | None | Additive if separate API layer |
| #56 DBML format | Feature | New format | Additive format value |
