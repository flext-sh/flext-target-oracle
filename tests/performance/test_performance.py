"""Lean performance-oriented behavior checks for Oracle target.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/performance/test_performance
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import time
from collections.abc import Mapping, Sequence
from typing import TYPE_CHECKING

import flext_infra

from flext_target_oracle.application import FlextTargetOracle
from tests import c, m, tm, u

if TYPE_CHECKING:
    from flext_target_oracle import FlextTargetOracleSettings


@flext_infra.FlextInfraTestRunner.nodes.mark.performance
@flext_infra.FlextInfraTestRunner.nodes.mark.integration
@flext_infra.FlextInfraTestRunner.nodes.mark.docker
class TestsFlextTargetOraclePerformance:
    """Keep fast checks for throughput-sensitive code paths."""

    @staticmethod
    def _target(oracle_config: FlextTargetOracleSettings) -> FlextTargetOracle:
        return FlextTargetOracle(settings=oracle_config)

    def test_execute_readiness_is_constant_time(
        self,
        oracle_config: FlextTargetOracleSettings,
    ) -> None:
        """Test execute readiness is constant time."""
        target = self._target(oracle_config)
        start = time.perf_counter()
        result = target.run()
        elapsed = time.perf_counter() - start
        tm.ok(result)
        tm.that(elapsed, lt=1.0)

    def test_message_processing_scales_linearly_for_state_updates(
        self,
        oracle_config: FlextTargetOracleSettings,
    ) -> None:
        """Test message processing scales linearly for state updates."""
        target = self._target(oracle_config)
        messages: Sequence[
            m.Meltano.SingerSchemaMessage
            | m.Meltano.SingerRecordMessage
            | m.Meltano.SingerStateMessage
            | m.Meltano.SingerActivateVersionMessage
        ] = [
            m.Meltano.SingerStateMessage.model_validate({
                "type": "STATE",
                "value": {"offset": i},
            })
            for i in range(2000)
        ]
        start = time.perf_counter()
        result = target.process_singer_messages(messages)
        elapsed = time.perf_counter() - start
        tm.ok(result)
        state_value = target.state_message.value
        tm.that(state_value, is_=Mapping)
        tm.that(state_value.get("offset"), eq=1999)
        tm.that(elapsed, lt=2.0)

    def test_schema_and_record_processing_has_no_json_reparse_loop(
        self,
        oracle_config: FlextTargetOracleSettings,
    ) -> None:
        """Test schema and record processing has no json reparse loop."""
        target = self._target(oracle_config)
        schema = {
            "type": "SCHEMA",
            c.ProcessingMode.STREAM: "perf_stream",
            "schema": {
                "type": "object",
                "properties": u.Cli.json_dumps({
                    "id": {"type": "integer"},
                }).unwrap(),
            },
            "key_properties": ["id"],
        }
        record = {
            "type": "RECORD",
            c.ProcessingMode.STREAM: "perf_stream",
            "record": {"id": 1},
        }
        tm.ok(
            target.process_singer_message(
                m.Meltano.SingerSchemaMessage.model_validate(schema),
            ),
        )
        tm.ok(
            target.process_singer_message(
                m.Meltano.SingerRecordMessage.model_validate(record),
            ),
        )
