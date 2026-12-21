# Paracelsus Roadmap

_Last reviewed: 2026-12-21 against `main` (`87f7e18`)_

## Policy and release strategy

- **No longer accepting third-party PRs.** Existing third-party PRs will be closed and useful ideas reimplemented internally.
- **Bug fixes ship first.** Correctness fixes are bundled into a bug-fix release before feature work starts.
- **Features second.** Features should be additive and backward compatible.
- **Compatibility guardrail.** If a feature requires a breaking change, make sure the bug-fix release ships before starting that work.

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
