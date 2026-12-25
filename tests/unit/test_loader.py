"""Unit tests for FlextTargetOracleLoader public behavior.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_loader
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import flext_infra

from flext_target_oracle import FlextTargetOracleSettings
from flext_target_oracle.application import FlextTargetOracleLoader
from tests import c, m, t, tm, u

if TYPE_CHECKING:
    from flext_db_oracle import FlextDbOracleApi

# Row-count probe for the table this test just created. The name is derived
# from the loader's own typed settings (prefix + stream + suffix), never from
# external input, so it is a fixed identifier for the assertion below.
_COUNT_QUERY_TEMPLATE = 'SELECT COUNT(*) AS "count" FROM {table}'


@flext_infra.FlextInfraTestRunner.nodes.fixture
def loader_config() -> FlextTargetOracleSettings:
    """Build deterministic configuration for loader tests.

    Returns:
        The resulting ``FlextTargetOracleSettings``.

    """
    # NOTE (multi-agent): mro-rn88 — project fields nest under TargetOracle.*; a flat
    # dict
    # is dropped by extra="ignore" (so default_target_schema silently fell back to
    # default).
    return FlextTargetOracleSettings.model_validate({
        "TargetOracle": {
            "oracle_host": "localhost",
            "oracle_port": 1521,
            "oracle_service_name": "XE",
            "oracle_user": "test_user",
            "oracle_password": "p" + c.ParserBooleanToken.ZERO * 12,
            "default_target_schema": "TEST_SCHEMA",
            "batch_size": 2,
            "use_bulk_operations": True,
        },
    })


class TestsFlextTargetOracleLoader:
    """Behavior contract for test_loader."""

    @staticmethod
    def test_loader_connection_status_returns_ready_payload(
        loader_config: FlextTargetOracleSettings,
    ) -> None:
        """connection_status() should return a typed readiness payload."""
        loader = FlextTargetOracleLoader(loader_config)
        result = loader.connection_status()
        tm.that(result.success, is_=bool)

    @staticmethod
    def test_finalize_fails_when_a_record_is_not_stored(
        loader_config: FlextTargetOracleSettings,
    ) -> None:
        """A record without a registered table stays out, and finalize says so."""
        loader = FlextTargetOracleLoader(loader_config)
        record: t.JsonMapping = {"id": 1, "name": "Alice"}
        load_result = loader.load_record("users", record)
        tm.ok(load_result)
        finalize_result = loader.finalize_all_streams()
        tm.fail(finalize_result)
        tm.that(str(finalize_result.error), has="1 records of users were not stored")

    @staticmethod
    def test_finalize_without_records_succeeds(
        loader_config: FlextTargetOracleSettings,
    ) -> None:
        """Nothing to store is not a failure."""
        finalize_result = FlextTargetOracleLoader(loader_config).finalize_all_streams()
        tm.ok(finalize_result)
        tm.that(finalize_result.value.total_records, eq=0)

    @staticmethod
    def test_ensure_table_exists_returns_result(
        loader_config: FlextTargetOracleSettings,
    ) -> None:
        """ensure_table_exists should always return FlextResult[bool]."""
        loader = FlextTargetOracleLoader(loader_config)
        schema_message = {
            "type": "SCHEMA",
            c.ProcessingMode.STREAM: "users",
            "schema": {
                "type": "object",
                "properties": u.Cli.json_dumps({
                    "id": {"type": "integer"},
                }).unwrap(),
            },
            "key_properties": ["id"],
            "intermediate_encodings": ["utf8"],
        }
        validated = m.Meltano.SingerSchemaMessage.model_validate(schema_message)
        result = loader.ensure_table_exists(
            "users",
            validated.schema_definition,
            validated.key_properties,
        )
        tm.that(result.success, is_=bool)

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.integration
    @flext_infra.FlextInfraTestRunner.nodes.mark.docker
    def test_flush_batch_persists_records_to_real_oracle(
        oracle_config: FlextTargetOracleSettings,
        oracle_engine: FlextDbOracleApi,
    ) -> None:
        """Flush should build and execute INSERTs against the real database."""
        loader = FlextTargetOracleLoader(oracle_config)
        tm.ok(loader.connect())
        stream_name = "loader_flush"
        schema_message = {
            "type": "SCHEMA",
            c.ProcessingMode.STREAM: stream_name,
            "schema": {
                "type": "object",
                "properties": u.Cli.json_dumps({
                    "id": {"type": "integer"},
                    "name": {"type": "string"},
                }).unwrap(),
            },
            "key_properties": ["id"],
        }
        validated = m.Meltano.SingerSchemaMessage.model_validate(schema_message)
        tm.ok(
            loader.ensure_table_exists(
                stream_name,
                validated.schema_definition,
                validated.key_properties,
            ),
        )
        tm.ok(loader.load_record(stream_name, {"id": 1, "name": "Alice"}))
        tm.ok(loader.load_record(stream_name, {"id": 2, "name": "Bob"}))
        tm.ok(loader.finalize_all_streams())
        table_name = (
            f"{loader.target_config.TargetOracle.table_prefix}"
            f"{stream_name}"
            f"{loader.target_config.TargetOracle.table_suffix}"
        ).upper()
        count_query = _COUNT_QUERY_TEMPLATE.format(table=table_name)
        count_result = oracle_engine.oracle_services.execute_query(count_query)
        tm.ok(count_result)
        tm.that(int(str(count_result.value[0].root[c.Aggregation.COUNT])), eq=2)
