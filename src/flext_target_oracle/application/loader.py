"""Oracle data loader for Singer target flushes.

All database operations delegate to the public flext-db-oracle API.

Copyright (c) 2025 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT

"""

from __future__ import annotations

from collections.abc import Mapping, MutableMapping, MutableSequence, Sequence
from datetime import datetime
from operator import itemgetter
from typing import ClassVar

from flext_core import e as core_e
from flext_db_oracle import FlextDbOracleApi, FlextDbOracleSettings
from flext_meltano import FlextMeltanoServiceBase

from flext_target_oracle import FlextTargetOracleSettings, c, m, p, r, t, u


class FlextTargetOracleLoader(FlextMeltanoServiceBase):
    """Oracle batch loader service for Singer target flushes.

    Buffers records per stream, maps Singer schemas to Oracle columns,
    and flushes batches exclusively through the public flext-db-oracle API.
    """

    class StreamColumnPlan:
        """Per-stream column build context shared while mapping schema fields."""

        def __init__(
            self,
            *,
            ignored_columns: frozenset[str],
            stream_mappings: Mapping[str, str],
            key_columns: Sequence[str],
            json_storage_enabled: bool,
            type_mapping: p.DbOracle.TypeMapping,
        ) -> None:
            """Hold the per-stream mapping context for column planning."""
            self.ignored_columns = ignored_columns
            self.stream_mappings = stream_mappings
            self.key_columns = key_columns
            self.json_storage_enabled = json_storage_enabled
            self.type_mapping = type_mapping

    @staticmethod
    def _default_record_buffers() -> MutableMapping[
        str,
        MutableSequence[t.JsonMapping],
    ]:
        """Return an empty typed buffer mapping for loader state."""
        empty_buffers: MutableMapping[str, MutableSequence[t.JsonMapping]] = {}
        return empty_buffers

    model_config: ClassVar = {"frozen": False}
    _target_config: FlextTargetOracleSettings
    _oracle_api: FlextDbOracleApi
    _record_buffers: MutableMapping[str, MutableSequence[t.JsonMapping]] = (
        m.PrivateAttr(default_factory=_default_record_buffers)
    )
    _stream_columns: MutableMapping[str, tuple[p.DbOracle.Column, ...]] = m.PrivateAttr(
        default_factory=dict[str, tuple[p.DbOracle.Column, ...]],
    )
    _stream_field_mappings: t.MutableStrPairTupleMapping = m.PrivateAttr(
        default_factory=dict[str, t.StrPairTuple],
    )
    _stream_key_columns: MutableMapping[str, Sequence[str]] = m.PrivateAttr(
        default_factory=dict[str, Sequence[str]],
    )
    _total_records: int = m.PrivateAttr(default_factory=lambda: 0)
    _sdc_timestamp_columns: ClassVar[Sequence[str]] = (
        "_SDC_EXTRACTED_AT",
        "_SDC_LOADED_AT",
    )

    @staticmethod
    def _normalize_log_value(value: t.Scalar) -> t.JsonValue:
        """Normalize logging payloads into scalar or string values.

        Args:
            value: Scalar payload value to normalize.

        Returns:
            The value in its string logging form.

        """
        return str(value)

    @staticmethod
    def _oracle_timestamp_text(value: t.JsonValue) -> str:
        """Normalize timestamp payloads to Oracle TIMESTAMP text.

        Args:
            value: ISO timestamp string, or any JSON value when no source
                timestamp exists.

        Returns:
            The Oracle TIMESTAMP text, falling back to the current UTC
            time when the value carries no usable timestamp.

        """
        if isinstance(value, str) and value:
            try:
                parsed: datetime = datetime.fromisoformat(value)
                return parsed.replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%S.%f")
            except ValueError:
                return value
        generated_at: datetime = u.generate_datetime_utc()
        return generated_at.replace(tzinfo=None).strftime("%Y-%m-%dT%H:%M:%S.%f")

    @classmethod
    def _with_oracle_timestamp_binds(cls, sql: str) -> str:
        """Wrap owner-managed SDC timestamp binds with Oracle conversion.

        Args:
            sql: SQL statement holding SDC timestamp bind placeholders.

        Returns:
            The SQL with ``TO_TIMESTAMP`` conversions applied to the SDC
            timestamp binds.

        """
        converted_sql = sql
        for column_name in cls._sdc_timestamp_columns:
            converted_sql = converted_sql.replace(
                f":{column_name}",
                f"TO_TIMESTAMP(:{column_name}, 'YYYY-MM-DD\"T\"HH24:MI:SS.FF6')",
            )
        return converted_sql

    def _loader_columns(
        self,
        stream_name: str,
        schema: t.JsonMapping,
        key_properties: Sequence[str] | None,
    ) -> p.Result[tuple[p.DbOracle.Column, ...]]:
        """Build and cache Oracle column metadata for one Singer stream.

        Args:
            stream_name: Name of the Singer stream to map.
            schema: Singer schema for the stream.
            key_properties: Singer key properties for the stream.

        Returns:
            The mapped Oracle columns for the stream, or a failure result
            when the schema is invalid.

        """
        try:
            return self._loader_columns_unchecked(stream_name, schema, key_properties)
        except c.ValidationError as exc:
            return r[tuple[p.DbOracle.Column, ...]].fail(
                f"Invalid Singer schema for {stream_name}: {exc}",
            )

    def _loader_columns_unchecked(
        self,
        stream_name: str,
        schema: t.JsonMapping,
        key_properties: Sequence[str] | None,
    ) -> p.Result[tuple[p.DbOracle.Column, ...]]:
        """Build Oracle column metadata after validation has been delegated.

        Args:
            stream_name: Name of the Singer stream to map.
            schema: Singer schema for the stream.
            key_properties: Singer key properties for the stream.

        Returns:
            The mapped Oracle columns for the stream, or a failure result
            when schema mapping or column mappings fail.

        """
        properties_value = schema.get("properties", {})
        properties = (
            u.json_mapping_adapter().validate_json(properties_value)
            if isinstance(properties_value, str)
            else u.json_mapping_adapter().validate_python(properties_value)
        )
        normalized_schema = u.json_mapping_adapter().validate_python({
            "properties": properties,
        })
        type_mapping_result = self.oracle_api.oracle_services.map_singer_schema(
            normalized_schema,
        )
        if type_mapping_result.failure:
            return r[tuple[p.DbOracle.Column, ...]].from_failure(type_mapping_result)
        column_mappings_result = u.Cli.json_loads(
            self.target_config.TargetOracle.column_mappings or "{}",
        )
        if column_mappings_result.failure:
            return r[tuple[p.DbOracle.Column, ...]].fail(
                f"Invalid column mappings for {stream_name}: "
                f"{column_mappings_result.error}",
            )
        column_mappings = u.json_mapping_adapter().validate_python(
            column_mappings_result.value,
        )
        stream_mappings = u.str_mapping_adapter().validate_python(
            column_mappings.get(stream_name, {}),
        )
        ignored_columns = frozenset(self.target_config.TargetOracle.ignored_columns)
        key_columns = tuple(
            (stream_mappings.get(key_name) or key_name).upper()
            for key_name in key_properties or ()
            if key_name not in ignored_columns
        )
        json_storage_enabled = self.target_config.TargetOracle.storage_mode in {
            c.TargetOracle.STORAGE_MODE_JSON,
            c.TargetOracle.STORAGE_MODE_HYBRID,
        }
        field_mappings: t.MutableStrPairSequence = []
        columns: list[p.DbOracle.Column] = []
        plan = FlextTargetOracleLoader.StreamColumnPlan(
            ignored_columns=ignored_columns,
            stream_mappings=stream_mappings,
            key_columns=key_columns,
            json_storage_enabled=json_storage_enabled,
            type_mapping=type_mapping_result.value,
        )
        for source_name, definition_value in properties.items():
            self._append_schema_column(
                plan,
                columns,
                field_mappings,
                source_name=source_name,
                definition_value=definition_value,
            )
        if json_storage_enabled:
            columns.append(
                m.DbOracle.Column(
                    name=self.target_config.TargetOracle.json_column_name.upper(),
                    data_type=c.DbOracle.DataType.CLOB.value,
                    nullable=True,
                ),
            )
        columns.extend(self._sdc_columns())
        ordered_columns = self._ordered_columns(columns)
        cached_columns = tuple(ordered_columns)
        self._stream_columns[stream_name] = cached_columns
        self._stream_field_mappings[stream_name] = tuple(field_mappings)
        self._stream_key_columns[stream_name] = key_columns
        return r[tuple[p.DbOracle.Column, ...]].ok(cached_columns)

    @staticmethod
    def _schema_field_type(definition: t.JsonMapping) -> str:
        """Return the effective non-null Singer field type.

        Args:
            definition: Singer JSON schema definition of one field.

        Returns:
            The first non-null declared type, or ``string`` when absent.

        """
        field_type_value = definition.get("type", "string")
        if isinstance(field_type_value, str):
            return field_type_value
        if isinstance(field_type_value, Sequence) and field_type_value:
            return next(
                (str(item) for item in field_type_value if str(item).lower() != "null"),
                "string",
            )
        return "string"

    def _append_schema_column(
        self,
        plan: StreamColumnPlan,
        columns: list[p.DbOracle.Column],
        field_mappings: t.MutableStrPairSequence,
        *,
        source_name: str,
        definition_value: t.JsonValue,
    ) -> None:
        """Append one mapped Oracle column when the Singer field is persisted.

        Args:
            plan: Per-stream column planning context.
            columns: Column list to append the mapped column to.
            field_mappings: Mapping list to append the source-to-target
                pair to.
            source_name: Singer field name.
            definition_value: Singer JSON schema definition of the field.

        """
        if source_name in plan.ignored_columns:
            return
        definition = (
            u.json_mapping_adapter().validate_python(definition_value)
            if isinstance(definition_value, Mapping)
            else u.json_mapping_adapter().validate_python({})
        )
        field_type = self._schema_field_type(definition)
        if plan.json_storage_enabled and field_type in {"array", "object"}:
            return
        target_name = plan.stream_mappings.get(source_name) or source_name
        field_mappings.append((source_name, target_name))
        column_name = target_name.upper()
        columns.append(
            m.DbOracle.Column(
                name=column_name,
                data_type=plan.type_mapping.mapping.get(
                    source_name,
                    c.DbOracle.DEFAULT_VARCHAR_TYPE,
                ),
                nullable=column_name not in plan.key_columns,
                primary_key=column_name in plan.key_columns,
            ),
        )

    @staticmethod
    def _sdc_columns() -> tuple[p.DbOracle.Column, m.DbOracle.Column]:
        """Return owner-managed SDC audit columns."""
        return (
            m.DbOracle.Column(
                name="_SDC_EXTRACTED_AT",
                data_type=c.DbOracle.DataType.TIMESTAMP.value,
                nullable=True,
            ),
            m.DbOracle.Column(
                name="_SDC_LOADED_AT",
                data_type=(
                    f"{c.DbOracle.DataType.TIMESTAMP.value} DEFAULT CURRENT_TIMESTAMP"
                ),
                nullable=True,
            ),
        )

    def _ordered_columns(
        self,
        columns: list[p.DbOracle.Column],
    ) -> list[p.DbOracle.Column]:
        """Apply configured column ordering.

        Args:
            columns: Columns to order.

        Returns:
            The columns ordered by the configured group priorities, or
            unchanged when ordering is not ``alphabetical``.

        """
        if self.target_config.TargetOracle.column_ordering != "alphabetical":
            return columns
        order_rules = {
            "primary_keys": 1,
            "regular_columns": 2,
            "audit_columns": 3,
            "sdc_columns": 4,
        }
        order_rules.update(self.target_config.TargetOracle.column_order_rules)

        def by_name(column: p.DbOracle.Column) -> str:
            return column.name

        primary_columns = sorted(
            [column for column in columns if column.primary_key],
            key=by_name,
        )
        sdc_columns = sorted(
            [column for column in columns if column.name.startswith("_SDC_")],
            key=by_name,
        )
        primary_names = frozenset(column.name for column in primary_columns)
        sdc_names = frozenset(column.name for column in sdc_columns)
        audit_columns = sorted(
            [
                column
                for column in columns
                if column.name not in primary_names
                and column.name not in sdc_names
                and (
                    column.data_type.startswith(c.DbOracle.DataType.TIMESTAMP.value)
                    or column.name.endswith("_AT")
                )
            ],
            key=by_name,
        )
        audit_names = frozenset(column.name for column in audit_columns)
        regular_columns = sorted(
            [
                column
                for column in columns
                if column.name not in primary_names
                and column.name not in sdc_names
                and column.name not in audit_names
            ],
            key=by_name,
        )
        grouped_columns = {
            "primary_keys": primary_columns,
            "regular_columns": regular_columns,
            "audit_columns": audit_columns,
            "sdc_columns": sdc_columns,
        }
        return [
            column
            for group_name, _priority in sorted(order_rules.items(), key=itemgetter(1))
            for column in grouped_columns.get(group_name, ())
        ]

    def __init__(self, settings: FlextTargetOracleSettings, **_data: t.Scalar) -> None:
        """Initialize loader with Oracle API using flext-db-oracle correctly.

        Args:
            settings: Typed target settings for the loader.

        Raises:
            FlextConnectionError: If the Oracle API cannot be created.

        """
        try:
            self._init_oracle_loader(settings)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            msg = f"Failed to create Oracle API: {exc}"
            raise core_e.FlextConnectionError(msg) from exc

    def _init_oracle_loader(self, settings: FlextTargetOracleSettings) -> None:
        """Initialize mutable loader state.

        Args:
            settings: Typed target settings driving the loader.

        """
        super().__init__()
        # NOTE (multi-agent): mro-rn88 — FlextDbOracleSettings namespaces its scalars
        # under
        # DbOracle.*; a flat dict is dropped by extra="ignore", leaving an empty config.
        oracle_config = FlextDbOracleSettings.model_validate({
            "DbOracle": {
                "host": settings.TargetOracle.oracle_host,
                "port": settings.TargetOracle.oracle_port,
                c.ContextKey.SERVICE_NAME: settings.TargetOracle.oracle_service_name,
                "username": settings.TargetOracle.oracle_user,
                "password": settings.TargetOracle.oracle_password,
            },
        })
        self._target_config = settings
        self._oracle_api = FlextDbOracleApi(settings=oracle_config)
        self._record_buffers = self._default_record_buffers()
        self._stream_columns = {}
        self._stream_field_mappings = dict[str, t.StrPairTuple]()
        self._stream_key_columns = {}
        self._total_records = 0

    @property
    def oracle_api(self) -> FlextDbOracleApi:
        """The Oracle API instance used for all database operations."""
        return self._oracle_api

    @property
    def record_buffers(
        self,
    ) -> MutableMapping[str, MutableSequence[t.JsonMapping]]:
        """The buffered records keyed by stream name."""
        return self._record_buffers

    @property
    def target_config(self) -> FlextTargetOracleSettings:
        """The typed target configuration for this loader."""
        return self._target_config

    @property
    def total_records(self) -> int:
        """The total number of records buffered across all streams."""
        return self._total_records

    def _run_connection_operation(
        self,
        *,
        operation_name: str,
        result: p.TargetOracle.ConnectionOperationResult,
    ) -> p.Result[bool]:
        """Normalize one connection operation result into a typed result.

        Args:
            operation_name: Operation label used in failure messages.
            result: Connection operation result to convert.

        Returns:
            The outcome of the connection operation.

        """
        try:
            if result.failure:
                return r[bool].fail(f"{operation_name} failed: {result.error}")
            return r[bool].ok(value=True)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            message = f"Failed to {operation_name.lower()} loader"
            self.logger.exception(message)
            self.log_error(message, error=str(exc))
            return r[bool].fail_op(operation_name.lower(), exc)

    def connect(self) -> p.Result[bool]:
        """Establish connection using underlying FlextDbOracleApi.

        Exposed for tests and parity with previous loader helpers.

        Returns:
            The outcome of the connection attempt.

        """
        return self._run_connection_operation(
            operation_name="Connect",
            result=self.oracle_api.connect(),
        )

    def disconnect(self) -> p.Result[bool]:
        """Disconnect underlying FlextDbOracleApi (exposed for tests).

        Returns:
            The outcome of the disconnect attempt.

        """
        return self._run_connection_operation(
            operation_name="Disconnect",
            result=self.oracle_api.disconnect(),
        )

    def ensure_table_exists(
        self,
        stream_name: str,
        schema: t.JsonMapping,
        key_properties: Sequence[str] | None = None,
    ) -> p.Result[bool]:
        """Ensure table exists using flext-db-oracle API with correct table creation.

        Args:
            stream_name: Name of the Singer stream backing the table.
            schema: Singer schema mapped to table columns.
            key_properties: Singer key properties mapped to primary keys.

        Returns:
            The outcome of ensuring the table exists.

        """
        try:
            return self._ensure_table_exists_unchecked(
                stream_name,
                schema,
                key_properties,
            )
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            self.log_error("Failed to ensure table exists", error=str(exc))
            return r[bool].fail_op("create table", exc)

    def _ensure_table_exists_unchecked(
        self,
        stream_name: str,
        schema: t.JsonMapping,
        key_properties: Sequence[str] | None,
    ) -> p.Result[bool]:
        """Ensure a table exists after exception handling has been delegated.

        Args:
            stream_name: Name of the Singer stream backing the table.
            schema: Singer schema mapped to table columns.
            key_properties: Singer key properties mapped to primary keys.

        Returns:
            The outcome of ensuring the table exists.

        """
        table_name = (
            f"{self.target_config.TargetOracle.table_prefix}"
            f"{(stream_name).replace(chr(45), chr(95)).replace(chr(46), chr(95))}"
            f"{self.target_config.TargetOracle.table_suffix}"
        ).upper()
        stream_columns_result = self._loader_columns(
            stream_name,
            schema,
            key_properties,
        )
        if stream_columns_result.failure:
            return r[bool].from_failure(stream_columns_result)
        with self.oracle_api as connected_api:
            return self._ensure_table_with_api(
                connected_api,
                stream_name,
                table_name,
                stream_columns_result.value,
            )

    def _ensure_table_with_api(
        self,
        connected_api: FlextDbOracleApi,
        stream_name: str,
        table_name: str,
        columns: tuple[p.DbOracle.Column, ...],
    ) -> p.Result[bool]:
        """Ensure the table exists using an already-connected Oracle API.

        Args:
            connected_api: Connected Oracle API to run DDL through.
            stream_name: Name of the Singer stream backing the table.
            table_name: Target table name.
            columns: Mapped Oracle columns for the table.

        Returns:
            The outcome of table creation, truncation, and index setup.

        """
        tables_result = connected_api.fetch_tables(
            schema=self.target_config.TargetOracle.default_target_schema,
        )
        if tables_result.failure:
            return r[bool].fail(f"Failed to check tables: {tables_result.error}")
        existing_tables = [table.upper() for table in tables_result.value or []]
        if table_name.upper() in existing_tables:
            return self._prepare_existing_table(connected_api, table_name)
        ddl_result = connected_api.oracle_services.create_table_ddl(
            table_name,
            columns,
            schema=self.target_config.TargetOracle.default_target_schema,
        )
        if ddl_result.failure:
            return r[bool].fail(f"Failed to build create table SQL: {ddl_result.error}")
        exec_result = connected_api.execute_sql(ddl_result.value)
        if exec_result.failure:
            return r[bool].fail(f"Failed to create table: {exec_result.error}")
        index_result = self._create_custom_indexes(
            connected_api,
            stream_name,
            table_name,
        )
        if index_result.failure:
            return index_result
        self.log_info(f"Created table {table_name}")
        return r[bool].ok(value=True)

    def _prepare_existing_table(
        self,
        connected_api: FlextDbOracleApi,
        table_name: str,
    ) -> p.Result[bool]:
        """Prepare an existing table before loading records.

        Args:
            connected_api: Connected Oracle API used for truncation.
            table_name: Target table name.

        Returns:
            The outcome of preparing the existing table.

        """
        if self.target_config.TargetOracle.truncate_before_load:
            truncate_sql = (
                f"TRUNCATE TABLE "
                f"{self.target_config.TargetOracle.default_target_schema}.{table_name}"
            )
            truncate_result = connected_api.execute_sql(truncate_sql)
            if truncate_result.failure:
                return r[bool].fail(
                    f"Failed to truncate table: {truncate_result.error}",
                )
            self.log_info(f"Truncated table {table_name}")
        self.log_info(f"Table {table_name} already exists")
        return r[bool].ok(value=True)

    def _create_custom_indexes(
        self,
        connected_api: FlextDbOracleApi,
        stream_name: str,
        table_name: str,
    ) -> p.Result[bool]:
        """Create configured custom indexes for a stream table.

        Args:
            connected_api: Connected Oracle API to run index DDL through.
            stream_name: Name of the Singer stream the indexes belong to.
            table_name: Target table name to index.

        Returns:
            The outcome of creating all configured indexes.

        """
        custom_indexes_result = u.Cli.json_loads(
            self.target_config.TargetOracle.custom_indexes or "{}",
        )
        if custom_indexes_result.failure:
            return r[bool].fail(
                f"Invalid custom indexes configuration: {custom_indexes_result.error}",
            )
        custom_indexes = u.json_mapping_adapter().validate_python(
            custom_indexes_result.value,
        )
        stream_indexes = u.json_mapping_sequence_adapter().validate_python(
            custom_indexes.get(stream_name, ()),
        )
        for raw_index in stream_indexes:
            index_columns_result = self._custom_index_columns(raw_index, stream_name)
            if index_columns_result.failure:
                return r[bool].from_failure(index_columns_result)
            raw_index_name = raw_index.get("name") or raw_index.get("index_name")
            index_name = str(
                raw_index_name or f"{table_name}_{index_columns_result.value[0]}_IDX",
            )[:30]
            index_payload = u.json_mapping_adapter().validate_python({
                "table_name": table_name,
                "index_name": index_name,
                "columns": index_columns_result.value,
                "unique": bool(raw_index.get("unique", False)),
                "schema_name": self.target_config.TargetOracle.default_target_schema,
            })
            index_sql_result = (
                connected_api.oracle_services.build_create_index_statement(
                    index_payload,
                )
            )
            if index_sql_result.failure:
                return r[bool].fail(
                    f"Failed to build create index SQL: {index_sql_result.error}",
                )
            index_exec_result = connected_api.execute_sql(index_sql_result.value)
            if index_exec_result.failure:
                return r[bool].fail(
                    f"Failed to create index: {index_exec_result.error}",
                )
        return r[bool].ok(value=True)

    @staticmethod
    def _custom_index_columns(
        raw_index: t.JsonMapping,
        stream_name: str,
    ) -> p.Result[list[str]]:
        """Normalize custom index columns.

        Args:
            raw_index: Custom index configuration entry.
            stream_name: Name of the Singer stream used in failure
                messages.

        Returns:
            The upper-cased index column names, or a failure result when
            the columns are missing or empty.

        """
        columns_value = raw_index.get("columns", ())
        if isinstance(columns_value, str) or not isinstance(columns_value, Sequence):
            return r[list[str]].fail(
                f"Custom index columns must be a sequence for {stream_name}",
            )
        index_columns = [str(column).upper() for column in columns_value]
        if not index_columns:
            return r[list[str]].fail(
                f"Custom index requires at least one column for {stream_name}",
            )
        return r[list[str]].ok(index_columns)

    def connection_status(self) -> p.Result[t.JsonMapping]:
        """Return the typed connection readiness payload for this target.

        Returns:
            The readiness payload with status, host, service, and schema,
            or a failure result when the connection test fails.

        """
        connection_result = self.test_connection()
        if connection_result.failure:
            return r[t.JsonMapping].fail_op(
                "Oracle connection",
                connection_result.error,
            )
        return r[t.JsonMapping].ok({
            "status": "ready",
            "host": self.target_config.TargetOracle.oracle_host,
            "service": self.target_config.TargetOracle.oracle_service_name,
            "schema": self.target_config.TargetOracle.default_target_schema,
        })

    def finalize_all_streams(self) -> p.Result[p.TargetOracle.LoaderFinalizeResult]:
        """Finalize all streams and return stats using standardized models.

        Returns:
            The finalize outcome with totals, per-stream buffer status,
            and the loading operation record.

        """
        try:
            return self._finalize_all_streams_unchecked()
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            self.log_error("Failed to finalize streams", error=str(exc))
            return r[p.TargetOracle.LoaderFinalizeResult].fail_op(
                "finalize streams",
                exc,
            )

    def _finalize_all_streams_unchecked(
        self,
    ) -> p.Result[p.TargetOracle.LoaderFinalizeResult]:
        """Finalize streams after exception handling has been delegated.

        Returns:
            The finalize outcome with totals, per-stream buffer status,
            and the loading operation record.

        """
        started_at = str(u.now())
        for stream_name, records in self.record_buffers.items():
            if records:
                result = self._flush_batch(stream_name)
                if result.failure:
                    return r[p.TargetOracle.LoaderFinalizeResult].fail(
                        f"{len(records)} records of {stream_name} were not stored: "
                        f"{result.error}",
                    )
        finalize_result = m.TargetOracle.LoaderFinalizeResult(
            total_records=self.total_records,
            streams_processed=len(self.record_buffers),
            status="completed",
            loading_operation=m.TargetOracle.LoaderOperation(
                stream_name="all_streams",
                started_at=started_at,
                completed_at=str(u.now()),
                records_loaded=self.total_records,
                records_failed=0,
            ),
            buffer_status={
                stream: len(records) for stream, records in self.record_buffers.items()
            },
        )
        return r[p.TargetOracle.LoaderFinalizeResult].ok(finalize_result)

    def insert_records(
        self,
        stream_name: str,
        records: Sequence[t.JsonMapping],
    ) -> p.Result[bool]:
        """Insert multiple records - convenience wrapper used by tests.

        Appends records to the internal buffer via load_record and flushes the batch.

        Args:
            stream_name: Name of the Singer stream to insert into.
            records: Records to buffer and flush.

        Returns:
            The outcome of loading the records and flushing the batch.

        """
        try:
            for record in records:
                load_res = self.load_record(stream_name, record)
                if load_res.failure:
                    return r[bool].fail(f"Failed to load record: {load_res.error}")
            return self._flush_batch(stream_name)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            self.log_error("Failed to insert records", error=str(exc))
            return r[bool].fail_op("insert records", exc)

    def load_record(
        self,
        stream_name: str,
        record_data: t.JsonMapping,
    ) -> p.Result[bool]:
        """Load record with batching.

        Args:
            stream_name: Name of the Singer stream the record belongs to.
            record_data: Singer record payload to buffer.

        Returns:
            The outcome of buffering the record and flushing when the
            batch is full.

        """
        try:
            return self._load_record_unchecked(stream_name, record_data)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            self.log_error("Failed to load record", error=str(exc))
            return r[bool].fail_op("load record", exc)

    def _load_record_unchecked(
        self,
        stream_name: str,
        record_data: t.JsonMapping,
    ) -> p.Result[bool]:
        """Load one record after exception handling has been delegated.

        Args:
            stream_name: Name of the Singer stream the record belongs to.
            record_data: Singer record payload to buffer.

        Returns:
            The outcome of buffering the record and flushing when the
            batch is full.

        """
        if stream_name not in self.record_buffers:
            empty_records: MutableSequence[t.JsonMapping] = []
            self.record_buffers[stream_name] = empty_records
        copied_record = u.json_dict_adapter().validate_python(record_data)
        self.record_buffers[stream_name].append(copied_record)
        self._total_records += 1
        if (
            len(self.record_buffers[stream_name])
            >= self.target_config.TargetOracle.batch_size
        ):
            return self._flush_batch(stream_name)
        return r[bool].ok(value=True)

    def log_error(self, message: str, **kwargs: t.Scalar) -> None:
        """Log error message.

        Args:
            message: Error message to log.
            **kwargs: Optional detail fields appended to the message.

        """
        if not kwargs:
            self.logger.error(message)
            return
        details = ", ".join(
            f"{key}={self._normalize_log_value(value)}" for key, value in kwargs.items()
        )
        self.logger.error("%s | %s", message, details)

    def log_info(self, message: str, **kwargs: t.Scalar) -> None:
        """Log info message.

        Args:
            message: Info message to log.
            **kwargs: Optional detail fields appended to the message.

        """
        if not kwargs:
            self.logger.info(message)
            return
        details = ", ".join(
            f"{key}={self._normalize_log_value(value)}" for key, value in kwargs.items()
        )
        self.logger.info("%s | %s", message, details)

    def test_connection(self) -> p.Result[bool]:
        """Test connection to Oracle database using flext-db-oracle API.

        Returns:
            The outcome of the connection test.

        """
        try:
            with self.oracle_api as connected_api:
                tables_result = connected_api.fetch_tables(
                    schema=self.target_config.TargetOracle.default_target_schema,
                )
                if tables_result.failure:
                    return r[bool].fail_op("Connection test", tables_result.error)
                self.log_info("Oracle connection established successfully")
                return r[bool].ok(value=True)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            self.log_error("Failed to connect to Oracle", error=str(exc))
            return r[bool].fail_op("connect to Oracle", exc)

    def _build_insert_parameters(
        self,
        stream_name: str,
        record: t.JsonMapping,
        loaded_at: str,
    ) -> p.Result[t.JsonMapping]:
        """Normalize one record into the owner-managed insert payload shape.

        Args:
            stream_name: Name of the Singer stream the record belongs to.
            record: Singer record payload to normalize.
            loaded_at: Load timestamp text applied when the record
                carries no extraction timestamp.

        Returns:
            The insert parameters keyed by column name, or a failure
            result when validation fails.

        """
        try:
            return self._build_insert_parameters_unchecked(
                stream_name,
                record,
                loaded_at,
            )
        except c.ValidationError as exc:
            return r[t.JsonMapping].fail(
                f"Invalid insert parameters for {stream_name}: {exc}",
            )

    def _build_insert_parameters_unchecked(
        self,
        stream_name: str,
        record: t.JsonMapping,
        loaded_at: str,
    ) -> p.Result[t.JsonMapping]:
        """Build insert parameters after validation handling has been delegated.

        Args:
            stream_name: Name of the Singer stream the record belongs to.
            record: Singer record payload to normalize.
            loaded_at: Load timestamp text for the SDC audit columns.

        Returns:
            The insert parameters keyed by column name, or a failure
            result when the stream has no registered schema.

        """
        stream_columns = self._stream_columns.get(stream_name, ())
        if not stream_columns:
            return r[t.JsonMapping].fail(
                f"No registered schema for stream {stream_name}",
            )
        column_names = frozenset(column.name for column in stream_columns)
        params: t.MutableJsonMapping = {
            column.name: None
            for column in stream_columns
            if not column.name.startswith("_SDC_")
        }
        for source_name, target_name in self._stream_field_mappings.get(
            stream_name,
            (),
        ):
            column_name = target_name.upper()
            if column_name in column_names:
                params[column_name] = record.get(target_name, record.get(source_name))
        if self.target_config.TargetOracle.storage_mode in {
            c.TargetOracle.STORAGE_MODE_JSON,
            c.TargetOracle.STORAGE_MODE_HYBRID,
        }:
            params[self.target_config.TargetOracle.json_column_name.upper()] = (
                u
                .json_mapping_adapter()
                .dump_json(record)
                .decode(
                    c.DEFAULT_ENCODING,
                )
            )
        params["_SDC_EXTRACTED_AT"] = self._oracle_timestamp_text(
            record.get("_sdc_extracted_at", loaded_at),
        )
        params["_SDC_LOADED_AT"] = loaded_at
        return r[t.JsonMapping].ok(u.json_mapping_adapter().validate_python(params))

    def _flush_batch(self, stream_name: str) -> p.Result[bool]:
        """Flush batch using flext-db-oracle API exclusively - NO direct SQLAlchemy.

        Args:
            stream_name: Name of the Singer stream to flush.

        Returns:
            The outcome of flushing the buffered records.

        """
        try:
            return self._flush_batch_unchecked(stream_name)
        except c.Meltano.SINGER_SAFE_EXCEPTIONS as exc:
            self.log_error("Failed to flush batch", error=str(exc))
            return r[bool].fail_op("flush batch", exc)

    def _flush_batch_unchecked(self, stream_name: str) -> p.Result[bool]:
        """Flush batch after exception handling has been delegated.

        Args:
            stream_name: Name of the Singer stream to flush.

        Returns:
            The outcome of flushing the buffered records.

        """
        records = self.record_buffers.get(stream_name, [])
        if not records:
            return r[bool].ok(value=True)
        table_name = (
            f"{self.target_config.TargetOracle.table_prefix}"
            f"{(stream_name).replace(chr(45), chr(95)).replace(chr(46), chr(95))}"
            f"{self.target_config.TargetOracle.table_suffix}"
        ).upper()
        schema_name = self.target_config.TargetOracle.default_target_schema
        full_table_name = f"{schema_name}.{table_name}"
        if not c.TargetOracle.QUALIFIED_IDENTIFIER_RE.fullmatch(full_table_name):
            return r[bool].fail_op("validate Oracle table identifier")
        loaded_at = self._oracle_timestamp_text(u.generate_datetime_utc().isoformat())
        with self.oracle_api as connected_api:
            return self._flush_batch_with_api(
                connected_api,
                stream_name,
                records,
                loaded_at=loaded_at,
            )

    def _flush_batch_with_api(
        self,
        connected_api: FlextDbOracleApi,
        stream_name: str,
        records: Sequence[t.JsonMapping],
        *,
        loaded_at: str,
    ) -> p.Result[bool]:
        """Flush buffered records using an already-connected Oracle API.

        Args:
            connected_api: Connected Oracle API executing the inserts.
            stream_name: Name of the Singer stream to flush.
            records: Buffered Singer records to insert.
            loaded_at: Load timestamp text for the SDC audit columns.

        Returns:
            The outcome of merge deletes and the batch insert.

        """
        table_name = (
            f"{self.target_config.TargetOracle.table_prefix}"
            f"{(stream_name).replace(chr(45), chr(95)).replace(chr(46), chr(95))}"
            f"{self.target_config.TargetOracle.table_suffix}"
        ).upper()
        schema_name = self.target_config.TargetOracle.default_target_schema
        stream_columns = self._stream_columns.get(stream_name, ())
        if not stream_columns:
            return r[bool].fail(f"No registered schema for stream {stream_name}")
        insert_sql_result = connected_api.oracle_services.build_insert_statement(
            table_name,
            [column.name for column in stream_columns],
            schema=schema_name,
        )
        if insert_sql_result.failure:
            return r[bool].fail(
                f"Failed to build insert SQL: {insert_sql_result.error}",
            )
        params_result = self._build_batch_parameters(
            stream_name,
            records,
            loaded_at,
        )
        if params_result.failure:
            return r[bool].from_failure(params_result)
        merge_result = self._replace_stored_keys(
            connected_api,
            stream_name,
            table_name,
            schema_name,
            params_result.value,
        )
        if merge_result.failure:
            return r[bool].from_failure(merge_result)
        insert_sql = self._with_oracle_timestamp_binds(insert_sql_result.value)
        result = connected_api.execute_many(insert_sql, merge_result.value)
        if result.failure:
            return r[bool].fail_op("Batch insert", result.error)
        self.record_buffers[stream_name] = list[t.JsonMapping]()
        self.log_info(f"Flushed {len(records)} records to {table_name}")
        return r[bool].ok(value=True)

    def _build_batch_parameters(
        self,
        stream_name: str,
        records: Sequence[t.JsonMapping],
        loaded_at: str,
    ) -> p.Result[list[t.JsonMapping]]:
        """Build validated insert parameters for buffered records.

        Args:
            stream_name: Name of the Singer stream the records belong to.
            records: Buffered Singer records to normalize.
            loaded_at: Load timestamp text for the SDC audit columns.

        Returns:
            The insert parameters for each record, or a failure result
            when any record fails to normalize.

        """
        params_list: list[t.JsonMapping] = []
        for record in records:
            params_result = self._build_insert_parameters(
                stream_name,
                record,
                loaded_at,
            )
            if params_result.failure:
                return r[list[t.JsonMapping]].from_failure(params_result)
            params_list.append(params_result.value)
        return r[list[t.JsonMapping]].ok(params_list)

    def _replace_stored_keys(
        self,
        connected_api: FlextDbOracleApi,
        stream_name: str,
        table_name: str,
        schema_name: str,
        params_list: list[t.JsonMapping],
    ) -> p.Result[list[t.JsonMapping]]:
        """Delete the stored rows a batch replaces and keep the last row of each key.

        Args:
            connected_api: Connected Oracle API executing the deletes.
            stream_name: Name of the Singer stream being loaded.
            table_name: Target table name.
            schema_name: Target schema name.
            params_list: Insert parameters supplying the key column
                values for each row.

        Returns:
            The rows to insert: every row when merge loading is disabled or the
            stream has no key columns.

        """
        merge_enabled = (
            self.target_config.TargetOracle.sdc_mode.lower()
            == c.TargetOracle.LOAD_METHOD_MERGE.lower()
            or self.target_config.TargetOracle.load_method
            in {c.TargetOracle.LOAD_METHOD_MERGE, c.TargetOracle.LOAD_METHOD_BULK_MERGE}
        )
        key_columns = self._stream_key_columns.get(stream_name)
        if not merge_enabled or not key_columns:
            return r[list[t.JsonMapping]].ok(params_list)
        delete_sql_result = connected_api.oracle_services.build_delete_statement(
            table_name,
            key_columns,
            schema=schema_name,
        )
        if delete_sql_result.failure:
            return r[list[t.JsonMapping]].fail(
                f"Failed to build merge delete SQL: {delete_sql_result.error}",
            )
        rows = {
            tuple(str(params[key]) for key in key_columns): params
            for params in params_list
        }
        kept = list(rows.values())
        delete_result = connected_api.execute_many(
            delete_sql_result.value,
            [{key: params[key] for key in key_columns} for params in kept],
        )
        if delete_result.failure:
            return r[list[t.JsonMapping]].fail_op("Merge delete", delete_result.error)
        return r[list[t.JsonMapping]].ok(kept)


__all__: list[str] = ["FlextTargetOracleLoader"]
