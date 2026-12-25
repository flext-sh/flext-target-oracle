"""Pytest Configuration and Test Fixtures - FLEXT Target Oracle.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT

"""

from __future__ import annotations

import contextlib
import os
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from flext_db_oracle import FlextDbOracleApi, FlextDbOracleSettings
from flext_tests import FlextTestsDocker

from tests import FlextTargetOracleLoader, FlextTargetOracleSettings, c, t, tk, tm, u

if TYPE_CHECKING:
    from collections.abc import Generator


def pytest_configure(config: pytest.Config) -> None:
    """Remove host FLEXT_TARGET_ORACLE_* env vars before settings singletons load."""
    _ = config
    for key in [key for key in os.environ if key.startswith("FLEXT_TARGET_ORACLE_")]:
        os.environ.pop(key, None)


@pytest.fixture
def isolate_target_oracle_env(
    monkeypatch: pytest.MonkeyPatch,
    request: pytest.FixtureRequest,
    reset_settings: None,
) -> None:
    """Keep unit tests deterministic regardless of host FLEXT_TARGET_ORACLE_* env."""
    _ = (request, reset_settings)
    for key in [key for key in os.environ if key.startswith("FLEXT_TARGET_ORACLE_")]:
        monkeypatch.delenv(key, raising=False)


@pytest.fixture(scope="session")
def docker_control() -> FlextTestsDocker:
    """Provide Docker control instance for tests.

    Returns:
        The resulting ``FlextTestsDocker``.

    """
    return tk.shared("flext-oracle-db-test")


@pytest.fixture(scope="session")
def shared_oracle_container(docker_control: FlextTestsDocker) -> str:
    """Serve the shared Oracle container and publish how to reach it.

    The container declares its own application user; the test reads that
    declaration and never keeps a second credential.

    Returns:
        The container name.

    """
    container = tm.ok(docker_control.execute())
    declared = tm.ok(
        docker_control.fetch_container_environment(
            container.name, ("APP_USER", "APP_USER_PASSWORD", "ORACLE_DATABASE")
        )
    )
    port = tm.ok(u.Tests.resolve_host_port(container, c.Tests.ORACLE_PORT))
    os.environ["TEST_ORACLE_HOST"] = c.Tests.ORACLE_HOST
    os.environ["TEST_ORACLE_PORT"] = str(port)
    os.environ["TEST_ORACLE_SERVICE"] = declared["ORACLE_DATABASE"].get_secret_value()
    os.environ["TEST_ORACLE_USER"] = declared["APP_USER"].get_secret_value()
    os.environ["TEST_ORACLE_PASSWORD"] = declared[
        "APP_USER_PASSWORD"
    ].get_secret_value()
    return container.name


@pytest.fixture(scope="session")
def oracle_engine(shared_oracle_container: str) -> Generator[FlextDbOracleApi]:
    """Create Oracle database API fixture for integration verification.

    Yields:
        Each ``FlextDbOracleApi``.

    """
    _ = shared_oracle_container
    api = FlextDbOracleApi(
        settings=FlextDbOracleSettings.model_validate({
            "DbOracle": {
                "host": os.environ["TEST_ORACLE_HOST"],
                "port": int(
                    os.environ["TEST_ORACLE_PORT"],
                ),
                c.ContextKey.SERVICE_NAME: os.environ["TEST_ORACLE_SERVICE"],
                "username": os.environ["TEST_ORACLE_USER"],
                "password": os.environ["TEST_ORACLE_PASSWORD"],
            },
        }),
    )
    connect_result = api.connect()
    _ = tm.ok(connect_result)
    health_result = api.oracle_services.execute_query('SELECT 1 AS "health" FROM DUAL')
    if health_result.failure:
        disconnect_result = api.disconnect()
        _ = disconnect_result
        pytest.fail(f"Oracle health check failed: {health_result.error}")
    yield api
    # Teardown must not turn a lost connection into an ERROR. When Oracle drops
    # mid-test the socket is already gone, so disconnect raises
    # ConnectionResetError from the driver and pytest reports the whole test as
    # errored even though the test itself skipped or passed. Losing a connection
    # that is already dead is not a teardown failure.
    with contextlib.suppress(OSError):
        _ = api.disconnect()


@pytest.fixture
def clean_database(oracle_engine: FlextDbOracleApi) -> None:
    """Clean database before each test."""
    tables_result = oracle_engine.oracle_services.execute_query(
        'SELECT table_name AS "table_name" FROM user_tables',
    )
    tm.ok(tables_result)
    tables = [str(row.root["table_name"]) for row in tables_result.value]
    for table in tables:
        drop_result = oracle_engine.execute_statement(
            f"DROP TABLE {table} CASCADE CONSTRAINTS",
        )
        tm.ok(drop_result)


@pytest.fixture
def oracle_config(
    shared_oracle_container: str,
    isolate_target_oracle_env: None,
) -> FlextTargetOracleSettings:
    """Create Oracle target configuration for tests.

    Returns:
        The resulting ``FlextTargetOracleSettings``.

    """
    _ = (shared_oracle_container, isolate_target_oracle_env)
    return FlextTargetOracleSettings.model_validate({
        "TargetOracle": {
            "oracle_host": os.environ["TEST_ORACLE_HOST"],
            "oracle_port": int(
                os.environ["TEST_ORACLE_PORT"],
            ),
            "oracle_service_name": os.environ["TEST_ORACLE_SERVICE"],
            "oracle_user": os.environ["TEST_ORACLE_USER"],
            "oracle_password": os.environ["TEST_ORACLE_PASSWORD"],
            "default_target_schema": c.Tests.TEST_SCHEMA,
            "batch_size": 1000,
            "table_prefix": "",
            "table_suffix": "",
            "use_bulk_operations": True,
            "parallel_degree": 1,
        },
    })


@pytest.fixture
def simple_schema() -> t.JsonMapping:
    """Return a simple Singer schema for testing."""
    return {
        "type": "SCHEMA",
        c.ProcessingMode.STREAM: "users",
        "schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer"},
                "name": {"type": "string"},
                "email": {"type": "string"},
                "created_at": {"type": "string", "format": "date-time"},
            },
        },
        "key_properties": ["id"],
    }


@pytest.fixture
def nested_schema() -> t.JsonMapping:
    """Nested Singer schema for JSON storage tests.

    Returns:
        The resulting ``t.JsonMapping``.

    """
    return {
        "type": "SCHEMA",
        c.ProcessingMode.STREAM: "orders",
        "schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer"},
                "customer": {"type": "object"},
                "items": {"type": "array"},
                "total": {"type": "number"},
            },
        },
        "key_properties": ["id"],
    }


@pytest.fixture
def singer_messages() -> Sequence[t.JsonValue]:
    """Complete Singer message stream for integration workflow tests.

    Returns:
        The resulting ``Sequence[t.JsonValue]``.

    """
    schema: t.JsonValue = {
        "type": "SCHEMA",
        c.ProcessingMode.STREAM: "users",
        "schema": {
            "type": "object",
            "properties": {
                "id": {"type": "integer"},
                "name": {"type": "string"},
                "email": {"type": "string"},
            },
        },
        "key_properties": ["id"],
    }
    first_record: t.JsonValue = {
        "type": "RECORD",
        c.ProcessingMode.STREAM: "users",
        "record": {"id": 1, "name": "John Doe", "email": "john@example.com"},
    }
    second_record: t.JsonValue = {
        "type": "RECORD",
        c.ProcessingMode.STREAM: "users",
        "record": {"id": 2, "name": "Jane Smith", "email": "jane@example.com"},
    }
    state: t.JsonValue = {
        "type": "STATE",
        "value": {"bookmarks": {"users": {"version": 1}}},
    }
    return (schema, first_record, second_record, state)


@pytest.fixture
def oracle_loader(
    oracle_config: FlextTargetOracleSettings,
    oracle_engine: FlextDbOracleApi,
) -> Generator[FlextTargetOracleLoader]:
    """Provide a connected FlextTargetOracleLoader instance.

    Yields:
        Each ``FlextTargetOracleLoader``.

    """
    _ = oracle_engine
    loader = FlextTargetOracleLoader(oracle_config)
    connect_result = loader.connect()
    _ = tm.ok(connect_result)
    yield loader
    # Same contract as the api fixture: a connection already dropped by the server
    # must not surface as a teardown ERROR.
    with contextlib.suppress(OSError):
        _ = loader.disconnect()


_PATH_MARKERS: Mapping[str, Sequence[str]] = {
    "unit": ("unit",),
    "integration": ("integration",),
    "e2e": ("e2e", "slow"),
    "performance": ("performance",),
}


def pytest_collection_modifyitems(items: Sequence[pytest.Item]) -> None:
    """Add markers to test items based on their location."""
    tests_dir = Path(__file__).resolve().parent
    for item in items:
        # Only apply environment isolation to real test items under tests/;
        # markdown-doc code blocks live in README/guides and do not need it.
        if not str(item.fspath).startswith(str(tests_dir)):
            continue
        item.add_marker(pytest.mark.usefixtures("isolate_target_oracle_env"))
        if "shared_oracle_container" in getattr(item, "fixturenames", ()):
            item.add_marker(pytest.mark.docker)
            item.add_marker(pytest.mark.oracle)
        fspath = str(item.fspath)
        for path_key, markers in _PATH_MARKERS.items():
            if path_key in fspath:
                for marker in markers:
                    item.add_marker(getattr(pytest.mark, marker))
                break


__all__ = [
    "clean_database",
    "docker_control",
    "isolate_target_oracle_env",
    "nested_schema",
    "oracle_config",
    "oracle_engine",
    "oracle_loader",
    "pytest_collection_modifyitems",
    "pytest_configure",
    "shared_oracle_container",
    "simple_schema",
    "singer_messages",
]
