# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Target Oracle. Utilities package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_target_oracle._utilities.base import FlextTargetOracleUtilitiesBase
    from flext_target_oracle._utilities.bootstrap import (
        FlextTargetOracleUtilitiesBootstrap,
    )
    from flext_target_oracle._utilities.errors import FlextTargetOracleUtilitiesErrors
    from flext_target_oracle._utilities.observability import (
        FlextTargetOracleUtilitiesObservability,
    )


__all__: tuple[str, ...] = (
    "FlextTargetOracleUtilitiesBase",
    "FlextTargetOracleUtilitiesBootstrap",
    "FlextTargetOracleUtilitiesErrors",
    "FlextTargetOracleUtilitiesObservability",
)

install_lazy_exports(
    __name__,
    globals(),
    {
        "FlextTargetOracleUtilitiesBase": ".base",
        "FlextTargetOracleUtilitiesBootstrap": ".bootstrap",
        "FlextTargetOracleUtilitiesErrors": ".errors",
        "FlextTargetOracleUtilitiesObservability": ".observability",
    },
    public_exports=__all__,
    deferred_members=(
        "FlextTargetOracleUtilitiesBootstrap",
        "FlextTargetOracleUtilitiesErrors",
        "FlextTargetOracleUtilitiesObservability",
    ),
)
