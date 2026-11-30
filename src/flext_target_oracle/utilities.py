# AUTO-GENERATED FILE — Regenerate with: make check
"""Utility helpers for Oracle Singer target integration.

Copyright (c) 2026 FLEXT Team. All rights reserved.
src/flext_target_oracle/utilities
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from flext_db_oracle import FlextDbOracleUtilities
from flext_meltano import FlextMeltanoUtilities

from flext_target_oracle._utilities import (
    FlextTargetOracleUtilitiesBootstrap,
    FlextTargetOracleUtilitiesErrors,
    FlextTargetOracleUtilitiesObservability,
)


class FlextTargetOracleUtilities(FlextMeltanoUtilities, FlextDbOracleUtilities):
    """Focused utility namespace used by Oracle target modules."""

    class TargetOracle(
        FlextTargetOracleUtilitiesBootstrap,
        FlextTargetOracleUtilitiesErrors,
        FlextTargetOracleUtilitiesObservability,
    ):
        """Oracle target utility namespace."""


u = FlextTargetOracleUtilities
__all__: list[str] = ["FlextTargetOracleUtilities", "u"]
