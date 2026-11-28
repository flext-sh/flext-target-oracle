# AUTO-GENERATED FILE — Regenerate with: make gen
"""Tests package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_db_oracle import e
    from flext_tests import api, d, h, r, td, tf, tk, tm, x

    from flext_target_oracle import (
        FlextTargetOracleCli,
        FlextTargetOracleConfig,
        FlextTargetOracleConstants,
        FlextTargetOracleModels,
        FlextTargetOracleProtocols,
        FlextTargetOracleService,
        FlextTargetOracleSettings,
        FlextTargetOracleTypes,
        FlextTargetOracleUtilities,
        FlextTargetOracleVersion,
        config,
        main,
        settings,
        target_oracle,
    )
    from flext_target_oracle.application import (
        FlextTargetOracle,
        FlextTargetOracleLoader,
    )
    from flext_target_oracle.application import (
        FlextTargetOracle,
        FlextTargetOracleLoader,
    )
    from tests.base import TestsFlextTargetOracleServiceBase, s
    from tests.conftest import (
        clean_database,
        docker_control,
        isolate_target_oracle_env,
        nested_schema,
        oracle_config,
        oracle_engine,
        oracle_loader,
        pytest_collection_modifyitems,
        pytest_configure,
        shared_oracle_container,
        simple_schema,
        singer_messages,
    )
    from tests.constants import TestsFlextTargetOracleConstants, c
    from tests.models import TestsFlextTargetOracleModels, m
    from tests.protocols import TestsFlextTargetOracleProtocols, p
    from tests.settings import TestsFlextTargetOracleSettings
    from tests.typings import TestsFlextTargetOracleTypes, t
    from tests.utilities import TestsFlextTargetOracleUtilities, u


__all__: tuple[str, ...] = (
    "FlextTargetOracle",
    "FlextTargetOracleCli",
    "FlextTargetOracleConfig",
    "FlextTargetOracleConstants",
    "FlextTargetOracleLoader",
    "FlextTargetOracleModels",
    "FlextTargetOracleProtocols",
    "FlextTargetOracleService",
    "FlextTargetOracleSettings",
    "FlextTargetOracleTypes",
    "FlextTargetOracleUtilities",
    "FlextTargetOracleVersion",
    "TestsFlextTargetOracleConstants",
    "TestsFlextTargetOracleModels",
    "TestsFlextTargetOracleProtocols",
    "TestsFlextTargetOracleServiceBase",
    "TestsFlextTargetOracleSettings",
    "TestsFlextTargetOracleTypes",
    "TestsFlextTargetOracleUtilities",
    "api",
    "c",
    "clean_database",
    "config",
    "d",
    "docker_control",
    "e",
    "h",
    "isolate_target_oracle_env",
    "m",
    "main",
    "nested_schema",
    "oracle_config",
    "oracle_engine",
    "oracle_loader",
    "p",
    "pytest_collection_modifyitems",
    "pytest_configure",
    "r",
    "s",
    "settings",
    "shared_oracle_container",
    "simple_schema",
    "singer_messages",
    "t",
    "target_oracle",
    "td",
    "tf",
    "tk",
    "tm",
    "u",
    "x",
)

install_lazy_exports(
    __name__,
    globals(),
    {
        "FlextTargetOracle": "flext_target_oracle.application",
        "FlextTargetOracleCli": "flext_target_oracle",
        "FlextTargetOracleConfig": "flext_target_oracle",
        "FlextTargetOracleConstants": "flext_target_oracle",
        "FlextTargetOracleLoader": "flext_target_oracle.application",
        "FlextTargetOracleModels": "flext_target_oracle",
        "FlextTargetOracleProtocols": "flext_target_oracle",
        "FlextTargetOracleService": "flext_target_oracle",
        "FlextTargetOracleSettings": "flext_target_oracle",
        "FlextTargetOracleTypes": "flext_target_oracle",
        "FlextTargetOracleUtilities": "flext_target_oracle",
        "FlextTargetOracleVersion": "flext_target_oracle",
        "TestsFlextTargetOracleConstants": ".constants",
        "TestsFlextTargetOracleModels": ".models",
        "TestsFlextTargetOracleProtocols": ".protocols",
        "TestsFlextTargetOracleServiceBase": ".base",
        "TestsFlextTargetOracleSettings": ".settings",
        "TestsFlextTargetOracleTypes": ".typings",
        "TestsFlextTargetOracleUtilities": ".utilities",
        "api": "flext_tests",
        "c": ".constants",
        "clean_database": ".conftest",
        "config": "flext_target_oracle",
        "d": "flext_tests",
        "docker_control": ".conftest",
        "e": "flext_db_oracle",
        "h": "flext_tests",
        "isolate_target_oracle_env": ".conftest",
        "m": ".models",
        "main": "flext_target_oracle",
        "nested_schema": ".conftest",
        "oracle_config": ".conftest",
        "oracle_engine": ".conftest",
        "oracle_loader": ".conftest",
        "p": ".protocols",
        "pytest_collection_modifyitems": ".conftest",
        "pytest_configure": ".conftest",
        "r": "flext_tests",
        "s": ".base",
        "settings": "flext_target_oracle",
        "shared_oracle_container": ".conftest",
        "simple_schema": ".conftest",
        "singer_messages": ".conftest",
        "t": ".typings",
        "target_oracle": "flext_target_oracle",
        "td": "flext_tests",
        "tf": "flext_tests",
        "tk": "flext_tests",
        "tm": "flext_tests",
        "u": ".utilities",
        "x": "flext_tests",
    },
    public_exports=__all__,
)
