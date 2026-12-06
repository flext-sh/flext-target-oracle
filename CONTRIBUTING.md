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

Thank you for your interest in contributing to FLEXT Target Oracle! This document
provides guidelines and instructions for contributing to the project.

**Revision:** 2026-12-06.1 · **Date:** 2026-12-06

**Author:** Marlon Costa <marlon.costa@datacosmos.com.br>

## 🏗️ Development Setup

### Prerequisites

- Python 3.13, as declared in [pyproject.toml](pyproject.toml)
- Docker and Docker Compose (for Oracle-backed tests)
- Mise and uv for tool and dependency management, provisioned through `make setup`
- Git and GNU Make

### Setting Up Your Development Environment

1. **Clone the repository:**

   ```bash
   git clone https://github.com/flext-sh/flext-target-oracle.git
   cd flext-target-oracle
   ```

1. **Install dependencies:**

   ```bash
   make setup
   ```

   Setup installs the committed `mise.lock` and `uv.lock`, including the declared
   extras and dependency groups, and configures the local Git hooks.

1. **Prepare Oracle-backed tests:**

   Ensure Docker and Docker Compose are available. The `shared_oracle_container`
   fixture in [tests/conftest.py](tests/conftest.py) starts or reuses the shared
   Oracle test container and prepares its test user. Follow the
   [connectivity prerequisites](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md#production-readiness-and-connectivity-tests)
   before running service-dependent tests.

1. **Run tests to verify setup:**

   ```bash
   make check
   make tests
   ```

## 🧪 Testing

### Test Structure

```text
tests/
├── unit/         # Fast unit tests with mocked dependencies
├── integration/  # Tests with real Oracle database
├── e2e/         # End-to-end workflow tests
└── performance/ # Performance benchmarks
```

### Running Tests

```bash
# Incremental tests selected by Testmon
make tests

# Complete applicable inventory, when explicitly required
make tests-full
```

The native runner owns selection across the unit, integration, end-to-end and
performance tests. It retains the Testmon database and records results under
`.reports/tests/`. Use [tests/unit/test_loader.py](tests/unit/test_loader.py) to
locate loader cases; the public test operations select the inventory without
manual file selectors. Coverage settings remain in [pyproject.toml](pyproject.toml).
See the [Build & Test contract](https://github.com/flext-sh/flext/blob/0.12.0-dev/AGENTS.md#build--test)
for the complete validation cycle.

### Writing Tests

1. **Unit Tests**: Mock all external dependencies

   ```python
   @pytest.mark.unit
   def test_feature(mock_oracle_api):
       # Test isolated functionality
   ```

1. **Integration Tests**: Use real Oracle database

   ```python
   @pytest.mark.integration
   @pytest.mark.oracle
   def test_database_operation(oracle_loader, oracle_engine):
       # Test with real database
   ```

1. **Use fixtures** from `conftest.py` for common test data and setup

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

Install or refresh the governed Git hooks through setup:

```bash
make setup
```

Setup provisions `prek` and installs the hooks that invoke
[.github/scripts/validate-git-hook.sh](.github/scripts/validate-git-hook.sh).
The runner supplies `PREK_HOOK_STAGE`, which the [Makefile](Makefile) uses to
select the commit-stage checks in [.pre-commit-config.yaml](.pre-commit-config.yaml).

## 🏛️ Architecture

### Key Components

1. **Target Class** (`src/flext_target_oracle/target.py`):

   - Main Singer target implementation
   - Implements `FlextSingerUnifiedInterface`
   - Handles message routing and state management

1. **Loader Class** (`src/flext_target_oracle/loader.py`):

   - Core data loading logic
   - DDL/DML operations via `flext-db-oracle`
   - Schema flattening and type mapping

1. **Configuration** (`src/flext_target_oracle/settings.py`):

   - Pydantic models for configuration
   - Validation and defaults
   - Feature flags and customization

1. **Exceptions** (`src/flext_target_oracle/exceptions.py`):

   - Custom exception hierarchy
   - Specific error scenarios

### Design Principles

1. **Railway-Oriented Programming**: Use `r` for error handling
1. **Dependency Injection**: Configuration-driven behavior
1. **Clean Architecture**: Separation of concerns
1. **Type Safety**: Strict typing throughout

## 🚀 Adding Features

### 1. Configuration Options

Add new fields to `FlextOracleTargetSettings`:

```python
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)


class FlextOracleTargetSettings(m.BaseModel):
    my_new_option: bool = u.Field(default=False, description="Enable my new feature")
```

### 2. New Functionality

1. Add logic to appropriate module
1. Add tests (unit + integration)
1. Update documentation
1. Add example if applicable

### 3. Database Features

For new DDL/DML operations:

1. Implement in `flext-db-oracle` first
1. Use via `FlextDbOracleApi` in loader
1. Never generate SQL directly in target

## 📚 Documentation

### Required Documentation

1. **Docstrings**: All public methods and classes
1. **Type hints**: Complete type annotations
1. **Examples**: For new features
1. **Tests**: Demonstrating usage

### Documentation Style

```python
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)


def process_record(
    self, stream_name: str, record: FlextTypes.Dict, schema: FlextTypes.Dict
) -> p.Result[bool]:
    """Process a single record for insertion.

    Args:
        stream_name: Name of the Singer stream
        record: Record data to process
        schema: Singer schema for validation

    Returns:
        r indicating success/failure

    Raises:
        FlextOracleTargetProcessingError: If processing fails
    """
```

## 🐛 Debugging

### Debug Mode

Set environment variables:

```bash
export FLEXT_DEBUG=true
export FLEXT_LOG_LEVEL=DEBUG
```

### Common Issues

1. **Import Errors**: Ensure all FLEXT dependencies are installed
1. **Oracle Connection**: Check Docker container is running
1. **Type Errors**: Run `make lints` to check types with Pyrefly

## 📦 Submitting Changes

### 1. Branch Naming

- `feature/description` - New features
- `fix/description` - Bug fixes
- `docs/description` - Documentation
- `refactor/description` - Code refactoring

### 2. Commit Messages

Follow conventional commits:

```text
feat: add bulk merge support
fix: handle NULL values in JSON columns
docs: update configuration examples
test: add performance benchmarks
```

### 3. Pull Request Process

1. **Create PR** with clear description
1. **Ensure CI passes** (all tests, linting)
1. **Update documentation** if needed
1. **Add tests** for new functionality
1. **Request review** from maintainers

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
