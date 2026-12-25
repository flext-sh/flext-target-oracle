# AGENTS.md — flext-target-oracle

Law: `~/.agents/rules/law.md`. Workspace contract: the branch-matched
[FLEXT root](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md)
(`../AGENTS.md` inside the workspace). This file holds only this package's facts.

**Package:** `flext_target_oracle` · deps: `flext-cli`, `flext-core`, `flext-db-oracle`,
`flext-meltano`

## Overview

Singer **target** (loader) for Oracle Database. Thin driver over `flext-meltano`
(ADR-006), delegating loading to `flext-db-oracle`.

## Structure

```text
src/flext_target_oracle/
├── api.py            # FlextTargetOracleService(FlextMeltanoTargetServiceBase)
├── cli.py            # main() -> FlextTargetOracleService().cli_main()
├── application/sink.py     # FlextTargetOracleSink — one table per stream
├── application/loader.py   # FlextTargetOracleLoader — DDL, batches, merge
├── constants.py typings.py protocols.py models.py utilities.py   # AUTO-GENERATED facets
└── _constants/ _protocols/ _typings/ _utilities/
```

## Code Map

| Symbol                     | Kind  | Location                | Role                                            |
| -------------------------- | ----- | ----------------------- | ----------------------------------------------- |
| `FlextTargetOracleService` | class | `api.py`                | declares the target name and the sink           |
| `FlextTargetOracleSink`    | class | `application/sink.py`   | raises when the loader does not store           |
| `FlextTargetOracleLoader`  | class | `application/loader.py` | table, batches and merge over `flext-db-oracle` |

## Conventions (specific to this package)

- **`api.py` declares and overrides nothing.** The sink raises on a failed store: a
  hidden failure moves the saved position past records that no run sends again (ADR-006).
- `--config` is a flat JSON of `settings.TargetOracle.*` and wins over the environment.
  An invalid value is reported by its field name only: it can be the password.
- Config/settings canonical pattern: ADR-005 (SSOT) and ADR-024 (DI config contract).
- Codemod governance (ast-grep + make mod): ADR-014.

## Commands

```bash
make setup
make check
make tests
```
