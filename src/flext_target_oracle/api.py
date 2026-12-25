"""FLEXT service orchestrator for target-oracle.

Thin facade — all infrastructure from ``FlextMeltanoTargetServiceBase`` via MRO.
Oracle sink creation requires FlextTargetOracleLoader integration.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from typing import Annotated, override

from flext_meltano import FlextMeltanoTargetServiceBase

from flext_target_oracle import c, m, p, r, t, u
from flext_target_oracle.application import FlextTargetOracle


class FlextTargetOracleService(FlextMeltanoTargetServiceBase):
    """Orchestrator for target-oracle. Loader-based, not Singer sink."""

    target_name: Annotated[
        t.NonEmptyStr,
        m.Field(description="Canonical Singer target identifier."),
    ] = "target-oracle"

    _client: FlextTargetOracle | None = m.PrivateAttr(default_factory=lambda: None)

    # NOTE (multi-agent): mro-rn88 — CQRS handlers: Command models are pure data; the
    # service (a flext-core FlextService via MRO) owns execution. Behavior moved here
    # out of the model layer to respect the c→t→p→m→u order and SRP.
    @staticmethod
    def run_about(
        command: p.TargetOracle.OracleTargetAboutCommand,
    ) -> p.Result[str]:
        """Return target metadata for the about command message.

        Args:
            command: About command carrying the requested output format.

        Returns:
            The project name, or its JSON metadata payload for the JSON
            output format.

        """
        payload: Mapping[str, str] = {
            "name": "flext-target-oracle",
            "description": "Singer target for Oracle loading",
            "format": command.format,
        }
        if command.format == c.TargetOracle.OUTPUT_FORMAT_TEXT:
            return r[str].ok("flext-target-oracle")
        return r[str].ok(
            u
            .str_mapping_adapter()
            .dump_json(payload)
            .decode(
                c.DEFAULT_ENCODING,
            ),
        )

    def run_load(
        self,
        command: p.TargetOracle.OracleTargetLoadCommand,
    ) -> p.Result[str]:
        """Load the Singer messages on standard input into Oracle.

        The base owns the protocol: it routes each message to the handlers below and
        flushes at every STATE message.

        Args:
            command: Load command carrying the config file.

        Returns:
            How many records were stored, or a failure when the settings, a
            message or a store fails.

        """
        settings_result = u.TargetOracle.load_target_settings(command.config_file)
        if settings_result.failure:
            return r[str].from_failure(settings_result)
        client = FlextTargetOracle(settings_result.value)
        self._client = client
        load_result = u.Meltano.process_stdin(self).flat_map(lambda _: self.flush())
        if load_result.failure:
            return r[str].from_failure(load_result)
        return r[str].ok(f"loaded {client.loader.total_records} records")

    @override
    def handle_schema(self, message: p.Meltano.SingerSchemaMessage) -> p.Result[bool]:
        """Prepare the table of a stream; a repeated SCHEMA changes nothing.

        Taps repeat SCHEMA messages, and preparing the table again would truncate the
        rows of this run when ``truncate_before_load`` is set.

        Returns:
            The outcome of preparing the table.

        """
        return self._with_client(
            lambda client: (
                r[bool].ok(value=True)
                if client.schemas.get(message.stream) == message
                else client.process_singer_message(message)
            ),
        )

    @override
    def handle_record(self, message: p.Meltano.SingerRecordMessage) -> p.Result[bool]:
        """Buffer one record for its table.

        Returns:
            The outcome of buffering the record.

        """
        return self._with_client(lambda client: client.process_singer_message(message))

    @override
    def flush(self, stream_name: str | None = None) -> p.Result[bool]:
        """Store every buffered record.

        Returns:
            Success only when no buffered record was left out.

        """
        _ = stream_name
        return self._with_client(lambda client: client.finalize().map(lambda _: True))

    def _with_client(
        self,
        operation: Callable[[FlextTargetOracle], p.Result[bool]],
    ) -> p.Result[bool]:
        """Run one operation on the client that ``run_load`` built.

        Returns:
            The operation outcome, or a failure outside a load.

        """
        if self._client is None:
            return r[bool].fail("target-oracle has no load in progress")
        return operation(self._client)

    @staticmethod
    def run_validate(
        command: p.TargetOracle.OracleTargetValidateCommand,
    ) -> p.Result[str]:
        """Validate target configuration from a validate command message.

        Args:
            command: Validate command carrying the configuration file.

        Returns:
            The validation acknowledgement, or a failure result when the
            settings cannot be loaded or violate a required field rule.

        """
        settings_result = u.TargetOracle.load_target_settings(command.config_file)
        if settings_result.failure:
            return r[str].from_failure(settings_result)
        settings = settings_result.value
        validation_result = (
            r[bool].fail("oracle_host is required")
            if not settings.TargetOracle.oracle_host
            else r[bool].fail("oracle_service_name is required")
            if not settings.TargetOracle.oracle_service_name
            else r[bool].fail("default_target_schema is required")
            if not settings.TargetOracle.default_target_schema
            else r[bool].fail("commit_interval must be <= batch size")
            if settings.TargetOracle.commit_interval > settings.TargetOracle.batch_size
            else r[bool].ok(value=True)
        )
        if validation_result.failure:
            return r[str].from_failure(validation_result)
        return r[str].ok("validation_ok")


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
