"""Behavior of ``target-oracle load`` through its console entry point.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_load_command
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import io
from typing import TYPE_CHECKING

import flext_infra
import pytest

from flext_target_oracle import FlextTargetOracleService
from flext_target_oracle.cli import FlextTargetOracleCli
from tests import c, m, tm

if TYPE_CHECKING:
    from pathlib import Path

    from flext_db_oracle import FlextDbOracleApi

    from flext_target_oracle import FlextTargetOracleSettings

_STREAM = "load_command"
_RECORD = f'{{"type":"RECORD","stream":"{_STREAM}","record":{{"id":1}}}}'
_SCHEMA = (
    f'{{"type":"SCHEMA","stream":"{_STREAM}","schema":{{"type":"object",'
    '"properties":{"id":{"type":"integer"}}},"key_properties":["id"]}'
)
_STATE = '{"type":"STATE","value":{"bookmarks":{"load_command":1}}}'


def _feed(monkeypatch: pytest.MonkeyPatch, *lines: str) -> None:
    """Put Singer lines on the standard input the target reads."""
    monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(lines)))


class TestsFlextTargetOracleLoadCommand:
    """The command stores what it receives or exits with a failure."""

    @staticmethod
    def test_a_record_that_cannot_be_stored_fails_the_command(
        monkeypatch: pytest.MonkeyPatch,
        capsys: pytest.CaptureFixture[str],
    ) -> None:
        """A RECORD without its SCHEMA is not stored: exit 1 and no position."""
        _feed(monkeypatch, _RECORD, _STATE)
        command = FlextTargetOracleCli()

        with pytest.raises(SystemExit) as failure:
            command.finalize_cli_result(command.run_cli(["load"]))

        tm.that(failure.value.code, eq=1)
        tm.that(capsys.readouterr().out, eq="")

    @staticmethod
    def test_invalid_input_fails(monkeypatch: pytest.MonkeyPatch) -> None:
        """Input that is not JSON is not ignored."""
        _feed(monkeypatch, "{ invalid }")
        tm.fail(FlextTargetOracleCli().run_cli(["load"]))

    @staticmethod
    def test_empty_input_loads_nothing(monkeypatch: pytest.MonkeyPatch) -> None:
        """An empty run succeeds and says that it stored no record."""
        _feed(monkeypatch)
        result = FlextTargetOracleCli().run_cli(["load"])
        tm.ok(result)
        tm.that(result.value, eq="loaded 0 records")

    @staticmethod
    @flext_infra.FlextInfraTestRunner.nodes.mark.integration
    @flext_infra.FlextInfraTestRunner.nodes.mark.docker
    def test_records_reach_the_table(
        monkeypatch: pytest.MonkeyPatch,
        tmp_path: Path,
        oracle_config: FlextTargetOracleSettings,
        oracle_engine: FlextDbOracleApi,
    ) -> None:
        """A repeated SCHEMA keeps the row, and the row is in the real database."""
        config_file = tmp_path / "config.json"
        config_file.write_text(oracle_config.model_dump_json(), encoding="utf-8")
        _feed(monkeypatch, _SCHEMA, _RECORD, _STATE, _SCHEMA)

        result = FlextTargetOracleService().run_load(
            m.TargetOracle.OracleTargetLoadCommand(config_file=str(config_file)),
        )

        tm.ok(result)
        tm.that(result.value, eq="loaded 1 records")
        count_result = oracle_engine.oracle_services.execute_query(
            'SELECT COUNT(*) AS "count" FROM LOAD_COMMAND',
        )
        tm.ok(count_result)
        tm.that(int(str(count_result.value[0].root[c.Aggregation.COUNT])), eq=1)
