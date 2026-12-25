"""Result and payload models for Oracle target operations.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import Annotated, Literal, Self

# NOTE (multi-agent): mro-rn88 — source `u` from flext_meltano (external, cycle-safe),
# not the own package facade, to avoid the models→utilities→client circular import.
from flext_meltano import m

from flext_target_oracle import t


class FlextTargetOracleModelsResults:
    """Result models MRO mixin for TargetOracle namespace."""

    class LoaderOperation(m.ArbitraryTypesModel):
        """Detailed load operation summary for all streams."""

        stream_name: Annotated[
            str,
            m.Field(
                ...,
                description="Logical stream identifier",
                validate_default=True,
            ),
        ]
        started_at: Annotated[
            str,
            m.Field(
                ...,
                description="Load operation start timestamp",
                validate_default=True,
            ),
        ]
        completed_at: Annotated[
            str,
            m.Field(
                ...,
                description="Load operation completion timestamp",
                validate_default=True,
            ),
        ]
        records_loaded: Annotated[
            t.NonNegativeInt,
            m.Field(..., description="Number of loaded records", validate_default=True),
        ]
        records_failed: Annotated[
            t.NonNegativeInt,
            m.Field(..., description="Number of failed records", validate_default=True),
        ]

    class LoaderFinalizeResult(m.ArbitraryTypesModel):
        """Loader finalization payload for flush operations."""

        total_records: Annotated[
            t.NonNegativeInt,
            m.Field(..., description="Total records processed", validate_default=True),
        ]
        streams_processed: Annotated[
            t.NonNegativeInt,
            m.Field(
                ...,
                description="Number of processed streams",
                validate_default=True,
            ),
        ]
        status: Annotated[
            Literal["completed"],
            m.Field(..., description="Finalization status", validate_default=True),
        ] = "completed"
        loading_operation: Annotated[
            FlextTargetOracleModelsResults.LoaderOperation,
            m.Field(description="Aggregated loading operation details"),
        ]
        buffer_status: Annotated[
            Mapping[str, int],
            m.Field(
                ...,
                description="Remaining buffered records by stream",
                validate_default=True,
            ),
        ]

    class LoadStatisticsModel(m.ArbitraryTypesModel):
        """Statistics for data load operation."""

        stream_name: Annotated[
            str,
            m.Field(..., description="Stream identifier", validate_default=True),
        ]
        total_records_processed: Annotated[
            t.NonNegativeInt,
            m.Field(..., description="Total processed records", validate_default=True),
        ]
        successful_records: Annotated[
            t.NonNegativeInt,
            m.Field(..., description="Successful records", validate_default=True),
        ]
        failed_records: Annotated[
            t.NonNegativeInt,
            m.Field(..., description="Failed records", validate_default=True),
        ]
        batches_processed: Annotated[
            t.NonNegativeInt,
            m.Field(..., description="Processed batch count", validate_default=True),
        ]

        def finalize(self) -> Self:
            """Finalize statistics and return self.

            Returns:
                The finalized statistics model.

            """
            return self


__all__: list[str] = ["FlextTargetOracleModelsResults"]
