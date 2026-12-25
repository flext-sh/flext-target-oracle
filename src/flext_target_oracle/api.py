"""FLEXT service orchestrator for target-oracle.

Thin facade over ``meltano.Target`` — all infrastructure from the base via MRO.
The sink factory is declared, never overridden.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import Annotated, ClassVar

from flext_meltano import FlextMeltanoTargetServiceBase

from flext_target_oracle import m, p, t
from flext_target_oracle.application import FlextTargetOracleSink


class FlextTargetOracleService(FlextMeltanoTargetServiceBase):
    """Orchestrator for target-oracle. All behavior from base via MRO."""

    target_name: Annotated[
        t.NonEmptyStr,
        m.Field(description="Canonical Singer target identifier."),
    ] = "target-oracle"

    sink_factory: ClassVar[p.Meltano.SinkFactory] = FlextTargetOracleSink


target_oracle: FlextTargetOracleService
"""The process-wide target_oracle facade singleton; resolved on first read."""


def __getattr__(name: str) -> FlextTargetOracleService:
    """Resolve the target_oracle singleton only when it is read.

    Returns:
        The validated process-wide singleton.

    Raises:
        AttributeError: For any other name.

    """
    if name == "target_oracle":
        return FlextTargetOracleService.fetch_global()
    raise AttributeError(name)


__all__: list[str] = ["FlextTargetOracleService", "target_oracle"]
