# AGENTS.md — flext-target-oracle

Law: `~/.agents/rules/law.md`. Workspace contract: the branch-matched
[FLEXT root](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md)
(`../AGENTS.md` inside the workspace). This file holds only this package's facts.

**Package:** `flext_target_oracle` · deps: `flext-cli`, `flext-core`, `flext-db-oracle`,
`flext-meltano`

## Overview

Singer **target** (loader) for Oracle Database. Thin driver over `flext-meltano`
(ADR-006), delegating loading to `flext-db-oracle`. This is the connector's **CQRS
variant**.

## Structure

```text
src/flext_target_oracle/
├── api.py            # FlextTargetOracleService(FlextMeltanoTargetServiceBase) — create_sink() raises (loader pattern, not Singer sink)
├── cli.py
├── _models/commands.py   # CQRS command DTOs — PURE DATA (no execute())
├── constants.py typings.py protocols.py models.py utilities.py   # AUTO-GENERATED facets
└── _constants/ _protocols/ _typings/ _utilities/
```

## Code Map

| Symbol                     | Kind   | Location              | Role                                                          |
| -------------------------- | ------ | --------------------- | ------------------------------------------------------------- |
| `FlextTargetOracleService` | class  | `api.py`              | target service; uses a loader pattern (rejects `create_sink`) |
| command DTOs               | models | `_models/commands.py` | pure-data CQRS commands                                       |

## Conventions (specific to this package)

- **CQRS:** command `_models` are data-only DTOs; **execution belongs to
  services/handlers**, never `execute()` on a model.
- Uses a loader pattern, not a Singer sink — `create_sink` intentionally raises.
- Oracle settings namespaced (`settings.DbOracle.*`).
- Config/settings canonical pattern: ADR-005 (SSOT) and ADR-024 (DI config contract).
- Codemod governance (ast-grep + make mod): ADR-014.

## Commands

```bash
make setup
make check
make tests
```
