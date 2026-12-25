"""Oracle sink of the target-oracle Singer target.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_target_oracle import FlextTargetOracleSettings, c, settings, u
from flext_target_oracle.application import FlextTargetOracleLoader

if TYPE_CHECKING:
    from flext_target_oracle import p, t


class FlextTargetOracleSink:
    """Loads the records of one stream into its table; the base owns the protocol.

    Every failure raises: the base then returns no position, and the next run sends
    the same records again (ADR-006).
    """

    def __init__(
        self,
        *,
        stream_name: str,
        schema: t.JsonMapping,
        key_properties: t.StrSequence,
        target_config: t.JsonMapping,
    ) -> None:
        """Prepare the table of the stream.

        Args:
            stream_name: Name of the Singer stream.
            schema: Singer schema of the stream.
            key_properties: Key properties of the stream.
            target_config: Flat target configuration; it wins over the settings.

        """
        self.stream_name = stream_name
        self.loader = FlextTargetOracleLoader(self._settings(target_config))
        self._require(
            self.loader.ensure_table_exists(stream_name, schema, key_properties)
        )

    @staticmethod
    def _settings(target_config: t.JsonMapping) -> FlextTargetOracleSettings:
        """Validate the configuration over the settings of the process.

        Returns:
            The settings of this run.

        Raises:
            ValueError: If the configuration is invalid. The message names each field
                and never its value, because a value can be the password.

        """
        try:
            return FlextTargetOracleSettings.model_validate({
                "TargetOracle": {
                    **settings.TargetOracle.model_dump(),
                    **target_config,
                },
            })
        except c.ValidationError as exc:
            fields = "; ".join(
                f"{error['loc'][-1]}: {error['msg']}"
                for error in exc.errors(include_input=False, include_context=False)
            )
            msg = f"invalid target-oracle configuration: {fields}"
        raise ValueError(msg)

    @staticmethod
    def _require[T](result: p.Result[T]) -> None:
        """Raise the failure of a loader operation.

        Raises:
            RuntimeError: If the operation failed.

        """
        if result.failure:
            raise RuntimeError(result.error)

    @staticmethod
    def start_drain() -> t.Meltano.MutableContainerValueMapping:
        """Open a drain cycle.

        Returns:
            The drain context passed to ``process_batch``.

        """
        return {}

    def process_record(
        self,
        record: t.Meltano.MutableContainerValueMapping,
        context: t.Meltano.MutableContainerValueMapping,
    ) -> None:
        """Buffer one record; the loader stores a full batch by itself."""
        _ = context
        self._require(
            self.loader.load_record(
                self.stream_name, u.json_mapping_adapter().validate_python(record)
            )
        )

    def process_batch(self, context: t.Meltano.MutableContainerValueMapping) -> None:
        """Store every buffered record."""
        _ = context
        self._require(self.loader.finalize_all_streams())

    def mark_drained(self) -> None:
        """Do nothing: the loader empties its buffer when it stores it."""


__all__: list[str] = ["FlextTargetOracleSink"]
