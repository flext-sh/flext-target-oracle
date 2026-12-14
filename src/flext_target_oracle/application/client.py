"""Oracle Singer target client implementation.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from collections.abc import MutableMapping, Sequence

import flext_target_oracle
from flext_target_oracle import FlextTargetOracleSettings, c, m, p, r, t, u
from flext_target_oracle.application import FlextTargetOracleLoader


class FlextTargetOracle:
    """Singer target client that coordinates schema and record loading."""

    def __init__(self, settings: FlextTargetOracleSettings) -> None:
        """Create target with validated settings and loader dependencies.

        Args:
            settings: Typed target settings driving the loader.

        """
        self.loader = FlextTargetOracleLoader(settings)
        self.schemas: MutableMapping[str, p.Meltano.SingerSchemaMessage] = {}
        self.state_message: p.Meltano.SingerStateMessage = m.Meltano.SingerStateMessage(
            type=c.Meltano.SingerMessageType.STATE,
            value={},
        )

    def discover_catalog(self) -> p.Result[p.Meltano.SingerCatalog]:
        """Return Singer-style catalog for known schemas."""
        catalog_entries: list[p.Meltano.SingerCatalogEntry] = []
        for stream_name, schema_message in self.schemas.items():
            entry_result = u.Meltano.build_catalog_entry(
                stream_name=stream_name,
                schema=schema_message.schema_definition,
                key_properties=schema_message.key_properties,
            )
            if entry_result.failure:
                return r[p.Meltano.SingerCatalog].from_failure(entry_result)
            catalog_entries.append(
                entry_result.value.model_copy(
                    update={
                        "metadata": [
                            m.Meltano.SingerCatalogMetadata(
                                breadcrumb=(),
                                metadata={
                                    "inclusion": "available",
                                    "table-name": (
                                        f"{
                                            (
                                                flext_target_oracle.settings
                                            ).TargetOracle.table_prefix
                                        }{
                                            stream_name.replace(
                                                chr(45), chr(95)
                                            ).replace(chr(46), chr(95))
                                        }{
                                            (
                                                flext_target_oracle.settings
                                            ).TargetOracle.table_suffix
                                        }"
                                    ).upper(),
                                    "schema-name": (
                                        (
                                            flext_target_oracle.settings
                                        ).TargetOracle.default_target_schema
                                    ),
                                },
                            ),
                        ],
                    },
                ),
            )
        return r[p.Meltano.SingerCatalog].ok(
            m.Meltano.SingerCatalog(
                type=c.Meltano.SingerMessageType.CATALOG,
                streams=tuple(
                    entry.model_dump(by_alias=True, mode="json")
                    for entry in catalog_entries
                ),
            ),
        )

    def run(
        self,
        payload: str | None = None,
    ) -> p.Result[p.TargetOracle.ExecuteResult]:
        """Execute readiness check or process one Singer JSON line.

        Args:
            payload: Singer JSON line to process, or ``None`` to only
                verify connectivity.

        Returns:
            The readiness payload, or a failure result when processing
            or the connectivity check fails.

        """
        if payload is not None:
            payload_result = self._execute_payload(payload)
            if payload_result.failure:
                return r[p.TargetOracle.ExecuteResult].from_failure(payload_result)
            return self._ready_result()
        connection_result = self.loader.test_connection()
        if connection_result.failure:
            return r[p.TargetOracle.ExecuteResult].from_failure(connection_result)
        return self._ready_result()

    @staticmethod
    def _ready_result() -> p.Result[p.TargetOracle.ExecuteResult]:
        """Return the canonical execute result payload."""
        return r[p.TargetOracle.ExecuteResult].ok(
            m.TargetOracle.ExecuteResult(
                name="flext-target-oracle",
                status="ready",
                oracle_host=flext_target_oracle.settings.TargetOracle.oracle_host,
                oracle_service=(
                    flext_target_oracle.settings
                ).TargetOracle.oracle_service_name,
            ),
        )

    def _execute_payload(self, payload: str) -> p.Result[bool]:
        """Parse and process one Singer JSON line.

        Args:
            payload: Singer JSON line to parse and process.

        Returns:
            The processing outcome, or a failure result when parsing or
            handling the message fails.

        """
        message_result = self._parse_singer_payload(payload)
        if message_result.failure:
            return r[bool].from_failure(message_result)
        message = message_result.value
        process_result = self.process_singer_message(message)
        if process_result.failure:
            return r[bool].from_failure(process_result)
        if isinstance(message, m.Meltano.SingerRecordMessage):
            finalize_result = self.loader.finalize_all_streams()
            if finalize_result.failure:
                return r[bool].from_failure(finalize_result)
        return r[bool].ok(value=True)

    def _parse_singer_payload(
        self,
        payload: str,
    ) -> p.Result[
        m.Meltano.SingerSchemaMessage
        | m.Meltano.SingerRecordMessage
        | m.Meltano.SingerStateMessage
        | m.Meltano.SingerActivateVersionMessage
    ]:
        """Parse one Singer JSON payload into its Pydantic message model.

        Args:
            payload: Singer JSON line to parse.

        Returns:
            The parsed Singer message, or a failure result when the
            payload is invalid.

        """
        try:
            raw = u.json_mapping_adapter().validate_json(payload)
            return self._parse_singer_mapping(raw)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            return r[
                m.Meltano.SingerSchemaMessage
                | m.Meltano.SingerRecordMessage
                | m.Meltano.SingerStateMessage
                | m.Meltano.SingerActivateVersionMessage
            ].fail(f"Invalid Singer payload: {exc}", exception=exc)

    @staticmethod
    def _parse_singer_mapping(
        raw: t.JsonMapping,
    ) -> p.Result[
        m.Meltano.SingerSchemaMessage
        | m.Meltano.SingerRecordMessage
        | m.Meltano.SingerStateMessage
        | m.Meltano.SingerActivateVersionMessage
    ]:
        """Parse one Singer mapping into its concrete message model.

        Args:
            raw: Raw Singer message mapping holding a ``type`` discriminator.

        Returns:
            The parsed Singer message, or a failure result when the
            message type is unsupported.

        """
        result_type = r[
            m.Meltano.SingerSchemaMessage
            | m.Meltano.SingerRecordMessage
            | m.Meltano.SingerStateMessage
            | m.Meltano.SingerActivateVersionMessage
        ]
        msg_type = str(raw.get("type", ""))
        if msg_type == c.Meltano.SingerMessageType.SCHEMA.value:
            schema_message = m.Meltano.SingerSchemaMessage.model_validate(raw)
            return result_type.ok(schema_message)
        if msg_type == c.Meltano.SingerMessageType.RECORD.value:
            record_message = m.Meltano.SingerRecordMessage.model_validate(raw)
            return result_type.ok(record_message)
        if msg_type == c.Meltano.SingerMessageType.STATE.value:
            state_message = m.Meltano.SingerStateMessage.model_validate(raw)
            return result_type.ok(state_message)
        if msg_type == c.Meltano.SingerMessageType.ACTIVATE_VERSION.value:
            activate_message = m.Meltano.SingerActivateVersionMessage.model_validate(
                raw,
            )
            return result_type.ok(activate_message)
        return result_type.fail(f"Unsupported Singer message type: {msg_type}")

    def finalize(self) -> p.Result[p.TargetOracle.LoaderFinalizeResult]:
        """Flush remaining batches and return loader statistics.

        Returns:
            The finalize outcome with totals, per-stream buffer status,
            and the loading operation record.

        """
        return self.loader.finalize_all_streams()

    def compute_implementation_metrics(self) -> p.TargetOracle.ImplementationMetrics:
        """Return static target metrics."""
        return m.TargetOracle.ImplementationMetrics(
            streams_configured=len(self.schemas),
            batch_size=flext_target_oracle.settings.TargetOracle.batch_size,
            use_bulk_operations=(
                flext_target_oracle.settings
            ).TargetOracle.use_bulk_operations,
        )

    def initialize(self) -> p.Result[bool]:
        """Initialize target by validating connectivity.

        Returns:
            The outcome of the connectivity validation.

        """
        return self.loader.test_connection()

    def process_singer_message(
        self,
        message: p.Meltano.SingerSchemaMessage
        | p.Meltano.SingerRecordMessage
        | p.Meltano.SingerStateMessage
        | p.Meltano.SingerActivateVersionMessage,
    ) -> p.Result[bool]:
        """Process a single Singer message.

        Args:
            message: Singer message to dispatch to its handler.

        Returns:
            The handling outcome for the message.

        """
        match message:
            case m.Meltano.SingerSchemaMessage() as schema_message:
                return self._handle_schema(schema_message)
            case m.Meltano.SingerRecordMessage() as record_message:
                return self._handle_record(record_message)
            case m.Meltano.SingerStateMessage() as state_message:
                return self._handle_state(state_message)
            case m.Meltano.SingerActivateVersionMessage() as activate_message:
                return self._handle_activate_version(activate_message)
            case _:
                return r[bool].fail(
                    f"Unsupported Singer message type: {type(message).__name__}"
                )

    def process_singer_messages(
        self,
        messages: Sequence[
            p.Meltano.SingerSchemaMessage
            | p.Meltano.SingerRecordMessage
            | p.Meltano.SingerStateMessage
            | p.Meltano.SingerActivateVersionMessage
        ],
    ) -> p.Result[p.TargetOracle.ProcessingSummary]:
        """Process SCHEMA/RECORD/STATE Singer messages.

        Args:
            messages: Singer messages to process in order.

        Returns:
            The processing summary, or a failure result when any message
            handling or the final flush fails.

        """
        processed = 0
        for message in messages:
            result = self.process_singer_message(message)
            if result.failure:
                return r[p.TargetOracle.ProcessingSummary].from_failure(result)
            processed += 1
        finalize_result = self.loader.finalize_all_streams()
        if finalize_result.failure:
            return r[p.TargetOracle.ProcessingSummary].from_failure(finalize_result)
        return r[p.TargetOracle.ProcessingSummary].ok(
            m.TargetOracle.ProcessingSummary(
                messages_processed=processed,
                streams=list(self.schemas.keys()),
                state=self.state_message.model_dump(by_alias=True, mode="json"),
            ),
        )

    def test_connection(self) -> p.Result[bool]:
        """Test Oracle connectivity through loader.

        Returns:
            The outcome of the connection test.

        """
        return self.loader.test_connection()

    def write_record(self, record_data: str) -> p.Result[bool]:
        """Write one Singer record payload to Oracle.

        Args:
            record_data: Singer RECORD message JSON to load.

        Returns:
            The outcome of buffering the record, or a failure result
            when the payload is invalid.

        """
        try:
            payload = m.Meltano.SingerRecordMessage.model_validate_json(record_data)
            return self.loader.load_record(payload.stream, payload.record)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            return r[bool].fail(f"Invalid record payload: {exc}", exception=exc)

    @staticmethod
    def _handle_activate_version(
        activate_message: p.Meltano.SingerActivateVersionMessage,
    ) -> p.Result[bool]:
        u.fetch_logger(__name__).info(
            "ACTIVATE_VERSION received for Oracle target",
            stream=activate_message.stream,
            version=activate_message.version,
        )
        return r[bool].ok(value=True)

    def _handle_record(
        self,
        record_message: p.Meltano.SingerRecordMessage,
    ) -> p.Result[bool]:
        load_result = self.loader.load_record(
            record_message.stream,
            record_message.record,
        )
        if load_result.failure:
            return r[bool].from_failure(load_result)
        return r[bool].ok(value=True)

    def _handle_schema(
        self,
        schema_message: p.Meltano.SingerSchemaMessage,
    ) -> p.Result[bool]:
        stream_name = schema_message.stream
        schema = schema_message.schema_definition
        ensure_result = self.loader.ensure_table_exists(
            stream_name,
            schema,
            schema_message.key_properties,
        )
        if ensure_result.failure:
            return r[bool].from_failure(ensure_result)
        self.schemas[stream_name] = schema_message
        return r[bool].ok(value=True)

    def _handle_state(
        self,
        state_message: p.Meltano.SingerStateMessage,
    ) -> p.Result[bool]:
        self.state_message = state_message
        return r[bool].ok(value=True)


__all__: list[str] = ["FlextTargetOracle"]
