# Contributing to FLEXT Target Oracle

<!-- TOC START -->

- [🏗️ Development Setup](#-development-setup)
  - [Prerequisites](#prerequisites)
  - [Setting Up Your Development Environment](#setting-up-your-development-environment)
- [🧪 Testing](#-testing)
  - [Test Structure](#test-structure)
  - [Running Tests](#running-tests)
  - [Writing Tests](#writing-tests)
- [📝 Code Style](#-code-style)
  - [Standards](#standards)
  - [Automated Checks](#automated-checks)
  - [Pre-commit Hooks](#pre-commit-hooks)
- [🏛️ Architecture](#-architecture)
  - [Key Components](#key-components)
  - [Design Principles](#design-principles)
- [🚀 Adding Features](#-adding-features)
  - [1. Configuration Options](#1-configuration-options)
  - [2. New Functionality](#2-new-functionality)
  - [3. Database Features](#3-database-features)
- [📚 Documentation](#-documentation)
  - [Required Documentation](#required-documentation)
  - [Documentation Style](#documentation-style)
- [🐛 Debugging](#-debugging)
  - [Debug Mode](#debug-mode)
  - [Common Issues](#common-issues)
- [📦 Submitting Changes](#-submitting-changes)
  - [1. Branch Naming](#1-branch-naming)
  - [2. Commit Messages](#2-commit-messages)
  - [3. Pull Request Process](#3-pull-request-process)
  - [4. PR Checklist](#4-pr-checklist)
- [🤝 Community](#-community)
  - [Getting Help](#getting-help)
  - [Code of Conduct](#code-of-conduct)
- [📄 License](#-license)

<!-- TOC END -->

**Revision:** 2026-12-16.1 · **Date:** 2026-12-16

**Author:** Marlon Costa <marlon.costa@datacosmos.com.br>

## 🏗️ Development Setup

### Prerequisites

- Python 3.13, as declared in [pyproject.toml](pyproject.toml)
- Docker and Docker Compose (for Oracle-backed tests)
- Mise and uv for tool and dependency management, provisioned through `make setup`
- Git and GNU Make

### Setting Up Your Development Environment

Run Make from the root of your active checkout. In a FLEXT workspace, use
the workspace root and follow the
[Build & Test contract](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md#build--test).
For a standalone checkout, follow these steps.

1. **Clone the repository**

   ```bash
   git clone https://github.com/flext-sh/flext-target-oracle.git
   cd flext-target-oracle
   ```

1. **Install dependencies**

   ```bash
   make setup
   ```

   Setup installs the committed `mise.lock` and `uv.lock`, including the declared
   extras and dependency groups, and configures the local Git hooks.

1. **Prepare Oracle-backed tests**

   Ensure Docker and Docker Compose are available. The `shared_oracle_container`
   fixture in [tests/conftest.py](tests/conftest.py) starts or reuses the shared
   Oracle test container and prepares its test user. Follow the
   [connectivity prerequisites](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md#production-readiness-and-connectivity-tests)
   before running service-dependent tests.

1. **Check the available commands and validate the checkout**

   ```bash
   make help
   make lints
   ```

## 🧪 Testing

### Test Structure

```text
tests/
├── unit/         # Component behavior, including Oracle-backed loader cases
├── integration/  # Interactions with Oracle Database
├── e2e/          # End-to-end workflow tests
└── performance/  # Performance benchmarks
```

### Running Tests

```bash
# Incremental tests selected by Testmon
make tests

# Focus on the loader in a standalone checkout
make tests TESTS=tests/unit/test_loader.py

# Complete applicable inventory, when explicitly required
make tests-full
```

Use `TESTS` to select paths or pytest node IDs. The runner records results under
`.reports/tests/`. Coverage settings live in [pyproject.toml](pyproject.toml).

### Writing Tests

Use the `oracle_loader` and `oracle_engine` fixtures from
[tests/conftest.py](tests/conftest.py) for database operations. The
[loader tests](tests/unit/test_loader.py) show how to buffer a record,
finalize a batch and check the rows persisted in Oracle. Derive expected
configuration values from the same typed settings the loader receives.

## 📝 Code Style

### Standards

- **Type Hints**: All code must be fully typed
- **Docstrings**: Google-style docstrings for all public APIs
- **Formatting**: Ruff (configured in `pyproject.toml`)
- **Imports**: Organized by Ruff's isort rules
- **Type Checking**: Pyrefly

### Automated Checks

```bash
# Converge generation, repairs and formatting locally, then validate
make check

# Read-only format, lint and type checks with Ruff and Pyrefly
make lints

# Complete validation, when explicitly required
make check-full
```

Run `make help` for the declared command surface. CI and commit hooks run the
validation phase without local convergence.

### Pre-commit Hooks

`make setup` provisions `prek` and installs the hooks that invoke
[.github/scripts/validate-git-hook.sh](.github/scripts/validate-git-hook.sh).
The runner supplies `PREK_HOOK_STAGE`, which the [Makefile](Makefile) uses to
select the commit-stage checks in [.pre-commit-config.yaml](.pre-commit-config.yaml).

## 🏛️ Architecture

### Key Components

- [FlextTargetOracleService](src/flext_target_oracle/api.py) declares the target
  name and its sink; the base of `flext-meltano` owns the Singer protocol.
- [FlextTargetOracleSink](src/flext_target_oracle/application/sink.py) prepares the
  table of a stream and loads its records.
- [FlextTargetOracleLoader](src/flext_target_oracle/application/loader.py)
  buffers records and uses `FlextDbOracleApi` for database operations.
- [FlextTargetOracleSettings](src/flext_target_oracle/_settings.py) validates
  runtime settings under `TargetOracle`.

### Design Principles

1. **Railway-Oriented Programming**: Use `r` for error handling
1. **Dependency Injection**: Configuration-driven behavior
1. **Clean Architecture**: Separation of concerns
1. **Type Safety**: Strict typing throughout

## 🚀 Adding Features

### 1. Configuration Options

Declare environment-specific options in the `TargetOracle` group of
`FlextTargetOracleSettings`. Pass the validated settings to the loader.
Keep project configuration in
[target-oracle.yaml](src/flext_target_oracle/config/target-oracle.yaml).

### 2. New Functionality

1. Add logic to appropriate module
1. Add tests (unit + integration)
1. Update documentation
1. Add example if applicable

### 3. Database Features

Implement database operations in `flext-db-oracle` first. Call them through
`FlextDbOracleApi` in the loader.

## 📚 Documentation

### Required Documentation

1. **Docstrings**: All public methods and classes
1. **Type hints**: Complete type annotations
1. **Examples**: For new features
1. **Tests**: Demonstrating usage

### Documentation Style

Describe inputs, return values and failure behavior. For example, the
`load_record` docstring in [loader.py](src/flext_target_oracle/application/loader.py)
explains when the loader buffers a record and when it flushes the batch.

## 🐛 Debugging

### Debug Mode

Pass the failing pytest node ID to `make tests` through `TESTS` and inspect
the test report. Exclude credentials and record contents from shared logs.

### Common Issues

1. **Import Errors**: Ensure all FLEXT dependencies are installed
1. **Oracle Connection**: Check Docker container is running
1. **Type Errors**: Run `make lints` to check types with Pyrefly

## 📦 Submitting Changes

### 1. Branch Naming

Use `ai-hub wip start` with your claimed Bead to create its dedicated
`wip/<bead-id>` branch and worktree from the integration tip.

### 2. Commit Messages

Use conventional commit messages that describe the change.

```text
feat: add bulk merge support
fix: handle NULL values in JSON columns
docs: update configuration examples
test: add performance benchmarks
```

### 3. Pull Request Process

1. Update the documentation and add tests for any new behavior.
1. Run `make lints` and the tests covering your change.
1. Use `ai-hub wip save` to validate the candidate and open a draft PR.
1. Request review and verify the required checks on the latest PR commit.

### 4. PR Checklist

- [ ] Tests pass locally (`make tests`)
- [ ] Code is formatted and validated (`make check`)
- [ ] Type checking passes (`make lints`)
- [ ] Documentation updated
- [ ] Changelog entry added (if applicable)

## 🤝 Community

### Getting Help

- Open an issue for bugs or features
- Check existing issues first
- Provide minimal reproducible examples

### Code of Conduct

- Be respectful and inclusive
- Welcome newcomers
- Focus on constructive feedback

## 📄 License

By contributing, you agree that your contributions will be licensed under the MIT
License.

---

Thank you for contributing to FLEXT Target Oracle! 🎯🐘
