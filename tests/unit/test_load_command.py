"""Behavior of ``target-oracle`` through its console entry point, without a server.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/unit/test_load_command
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING, override

from flext_infra import FlextInfraTestRunner
from flext_tests import FlextTestsSingerTargetContract

from tests import main, tm, u

if TYPE_CHECKING:
    from pathlib import Path

    from tests import t

_SCHEMA = (
    '{"type":"SCHEMA","stream":"s","schema":{"type":"object",'
    '"properties":{"id":{"type":"integer"}}},"key_properties":["id"]}'
)


def _config(directory: Path, config: t.JsonDict) -> t.StrSequence:
    """Write the configuration file of a run.

    Returns:
        The command-line arguments that select it.

    """
    path = directory / "config.json"
    path.write_text(u.Cli.json_dumps(config).unwrap(), "utf-8")
    return ["--config", str(path)]


class TestsFlextTargetOracleLoadCommand(FlextTestsSingerTargetContract):
    """Without a server the command fails and returns no position."""

    @staticmethod
    @override
    def main(args: t.StrSequence) -> int:
        return main(args)

    @staticmethod
    @override
    def arguments(directory: Path) -> t.StrSequence:
        return _config(directory, {"oracle_host": "127.0.0.1", "oracle_port": 1})

    @staticmethod
    @override
    def stored(directory: Path) -> int:
        _ = directory
        return 0

    @staticmethod
    def test_empty_input_loads_nothing(tmp_path: Path) -> None:
        """A run without messages needs no server and returns no position."""
        output = u.Tests.cli_in_process(main, _config(tmp_path, {}), stdin="")
        tm.that(output.exit_code, eq=0)
        tm.that(output.stdout, eq="")

    @staticmethod
    @FlextInfraTestRunner.nodes.mark.parametrize(
        ("config", "field"),
        [
            ({"oracle_password": 987654}, "oracle_password"),
            ({"TargetOracle": {"oracle_password": "987654"}}, "TargetOracle"),
        ],
    )
    def test_an_invalid_configuration_names_the_field_and_hides_its_value(
        tmp_path: Path, config: t.JsonDict, field: str
    ) -> None:
        """The failure is useful, and no part of the password reaches the output."""
        output = u.Tests.cli_in_process(main, _config(tmp_path, config), stdin=_SCHEMA)
        tm.that(output.exit_code, eq=1)
        tm.that(output.stderr, has=field)
        tm.that(output.stderr + output.stdout, lacks="987654")
