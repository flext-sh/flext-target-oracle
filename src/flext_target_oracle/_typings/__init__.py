# AUTO-GENERATED FILE — Regenerate with: make check
"""Flext Target Oracle. Typings package.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_core.lazy import install_lazy_exports

if TYPE_CHECKING:
    from flext_target_oracle._typings.base import FlextTargetOracleTypesBase


_LAZY_IMPORTS: dict[str, str | tuple[str, str]] = {
    "FlextTargetOracleTypesBase": ".base",
}
__all__ = ("FlextTargetOracleTypesBase",)

install_lazy_exports(__name__, globals(), _LAZY_IMPORTS)
