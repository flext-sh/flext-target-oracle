"""target-oracle runs the contract of every FLEXT Singer target on a real Oracle.

Copyright (c) 2026 FLEXT Team. All rights reserved.
tests/e2e/test_singer
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

import os
from typing import TYPE_CHECKING, override

from flext_db_oracle import FlextDbOracleApi, FlextDbOracleSettings
from flext_infra import FlextInfraTestRunner
from flext_tests import FlextTestsSingerTargetContract

from tests import c, main, tm, u

if TYPE_CHECKING:
    from pathlib import Path

    from tests import t


@FlextInfraTestRunner.nodes.mark.docker
@FlextInfraTestRunner.nodes.mark.usefixtures("clean_database")
class TestsFlextTargetOracleSinger(FlextTestsSingerTargetContract):
    """The record is a row of the real table when the command returns its position."""

    @staticmethod
    @override
    def main(args: t.StrSequence) -> int:
        return main(args)

    @staticmethod
    @override
    def arguments(directory: Path) -> t.StrSequence:
        config = directory / "config.json"
        config.write_text(
            u.Cli.json_dumps({
                "oracle_host": os.environ["TEST_ORACLE_HOST"],
                "oracle_port": int(os.environ["TEST_ORACLE_PORT"]),
                "oracle_service_name": os.environ["TEST_ORACLE_SERVICE"],
                "oracle_user": os.environ["TEST_ORACLE_USER"],
                "oracle_password": os.environ["TEST_ORACLE_PASSWORD"],
                "default_target_schema": c.Tests.TEST_SCHEMA,
            }).unwrap(),
            "utf-8",
        )
        return ["--config", str(config)]

    @staticmethod
    @override
    def stored(directory: Path) -> int:
        _ = directory
        settings = FlextDbOracleSettings.model_validate({
            "DbOracle": {
                "host": os.environ["TEST_ORACLE_HOST"],
                "port": int(os.environ["TEST_ORACLE_PORT"]),
                c.ContextKey.SERVICE_NAME: os.environ["TEST_ORACLE_SERVICE"],
                "username": os.environ["TEST_ORACLE_USER"],
                "password": os.environ["TEST_ORACLE_PASSWORD"],
            },
        })
        with FlextDbOracleApi(settings=settings) as api:
            rows = tm.ok(api.oracle_services.execute_query("SELECT id FROM contract"))
        return len(rows)
