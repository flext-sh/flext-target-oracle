# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Target Oracle.application package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_target_oracle.application.client import FlextTargetOracle
    from flext_target_oracle.application.loader import FlextTargetOracleLoader


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextTargetOracle": ".client",
    "FlextTargetOracleLoader": ".loader",
}
__all__ = ("FlextTargetOracle", "FlextTargetOracleLoader")

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
