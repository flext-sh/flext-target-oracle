# AUTO-GENERATED FILE — Regenerate with: make check
"""Target Oracle constants facade.

Copyright (c) 2026 FLEXT Team. All rights reserved.
src/flext_target_oracle/constants
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from flext_db_oracle import FlextDbOracleConstants
from flext_meltano import FlextMeltanoConstants

from flext_target_oracle._constants import FlextTargetOracleConstantsBase


class FlextTargetOracleConstants(FlextMeltanoConstants, FlextDbOracleConstants):
    """Oracle target constant facade."""

    class TargetOracle(FlextTargetOracleConstantsBase):
        """Oracle target constant namespace."""


c = FlextTargetOracleConstants
__all__: list[str] = ["FlextTargetOracleConstants", "c"]
