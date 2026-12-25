# Singer SDK Integration Guide

<!-- TOC START -->

- [Overview](#overview)
- [Singer Protocol Implementation](#singer-protocol-implementation)
  - [Message Types Supported](#message-types-supported)
- [Current Implementation Status](#current-implementation-status)
  - [✅ Implemented Features](#implemented-features)
  - [❌ Missing Singer SDK Compliance](#missing-singer-sdk-compliance)
- [Meltano Integration](#meltano-integration)
  - [Configuration Schema](#configuration-schema)
  - [Meltano Execution](#meltano-execution)
- [Data Loading Patterns](#data-loading-patterns)
  - [Table Creation Strategy](#table-creation-strategy)
  - [Record Processing Flow](#record-processing-flow)
  - [Batch Processing Configuration](#batch-processing-configuration)
- [Performance Optimization](#performance-optimization)
  - [Batch Size Tuning](#batch-size-tuning)
  - [Oracle-Specific Optimizations](#oracle-specific-optimizations)
- [Error Handling and Reliability](#error-handling-and-reliability)
  - [r Error Patterns](#r-error-patterns)
  - [Transaction Management](#transaction-management)
- [Testing Singer Integration](#testing-singer-integration)
  - [Unit Testing Singer Messages](#unit-testing-singer-messages)
  - [Integration Testing with Singer Ecosystem](#integration-testing-with-singer-ecosystem)
- [Compliance Roadmap](#compliance-roadmap)
  - [Version 0.9.9 Requirements](#version-099-requirements)
  - [Version 1.1.0 Enhancements](#version-110-enhancements)
  - [Version 1.2.0 Advanced Features](#version-120-advanced-features)

<!-- TOC END -->

**FLEXT Target Oracle - Singer Protocol Compliance Documentation**

## Overview

FLEXT Target Oracle provides Oracle loading components for Singer-oriented
integrations.

The current [public service](https://github.com/flext-sh/flext-target-oracle/blob/0.12.0-dev/src/flext_target_oracle/api.py) is `FlextTargetOracleService`, exposed as
`target_oracle` and based on `FlextMeltanoTargetServiceBase`. It declares
one sink, `FlextTargetOracleSink`, which loads each stream into its table.
`target-oracle --config FILE < messages` stores the records and returns the positions
on standard output; it exits 1 when any record is not stored. `FILE` is a flat JSON of
the target settings, such as `oracle_host`.

Use the current [settings model](https://github.com/flext-sh/flext-target-oracle/blob/0.12.0-dev/src/flext_target_oracle/_settings.py) through its `TargetOracle`
namespace. The implementation-status table and compliance roadmap below are the
2025-08-04 baseline, not current acceptance receipts. Their open findings remain
subject to source review and native runtime evidence.

## Singer Protocol Implementation

### Message Types Supported

#### SCHEMA Messages

```json
{
  "type": "SCHEMA",
  "stream": "users",
  "schema": {
    "type": "object",
    "properties": {
      "id": { "type": "integer" },
      "name": { "type": "string" },
      "email": { "type": "string", "format": "email" }
    }
  },
  "key_properties": ["id"]
}
```

**Implementation**:

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)


def _handle_schema(self, message: p.Dict) -> p.Result[bool]:
    """Handle SCHEMA message with table creation/evolution."""
    stream_name = message.get(c.ProcessingMode.STREAM)
    schema = message.get("schema", {})

    # Ensure target table exists
    result = self._loader.ensure_table_exists(stream_name, schema)
    if result.success:
        logger.info(f"Schema processed for stream: {stream_name}")

    return result
```

#### RECORD Messages

```json
{
  "type": "RECORD",
  "stream": "users",
  "record": {
    "id": 1,
    "name": "John Doe",
    "email": "john@example.com"
  },
  "time_extracted": "2025-08-04T10:00:00.000000Z"
}
```

**Implementation**:

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)


def _handle_record(self, message: p.Dict) -> p.Result[bool]:
    """Handle RECORD message with batched loading."""
    stream_name = message.get(c.ProcessingMode.STREAM)
    record_data = message.get("record")

    if not isinstance(stream_name, str) or not isinstance(record_data, dict):
        return r[bool].fail("Record message missing stream or data")

    return self._loader.load_record(stream_name, record_data)
```

#### STATE Messages

```json
{
  "type": "STATE",
  "value": {
    "bookmarks": {
      "users": {
        "last_updated": "2025-08-04T10:00:00.000000Z"
      }
    }
  }
}
```

**Implementation**:

```python
from __future__ import annotations

from flext_target_oracle import p, r, u

logger = u.fetch_logger(__name__)


def _handle_state(message: p.Dict) -> p.Result[bool]:
    """Handle STATE message - forwarded to orchestrator."""
    # State messages are typically handled by Meltano/orchestrator
    logger.debug("State message received - forwarding to Meltano", state=message)
    return r[bool].ok(value=True)
```

## Current Implementation Status

Historical implementation assessment recorded on 2025-08-04. The table and
missing-method checklist retain that scope; this documentation update neither
confirms those statuses for the current implementation nor closes the findings.

### ✅ Implemented Features

| Feature                  | Status      | Implementation              |
| ------------------------ | ----------- | --------------------------- |
| SCHEMA message handling  | ✅ Complete | `_handle_schema()`          |
| RECORD message handling  | ✅ Complete | `_handle_record()`          |
| STATE message handling   | ✅ Complete | `_handle_state()`           |
| Batch processing         | ✅ Complete | Configurable batch sizes    |
| Error handling           | ✅ Complete | r pattern                   |
| JSON storage             | ✅ Complete | CLOB-based flexible storage |
| Configuration validation | ✅ Complete | Pydantic + domain rules     |

### ❌ Missing Singer SDK Compliance

> ⚠️ **Critical Issue**: Missing standard Singer Target methods required for full SDK
> compliance

| Missing Method           | Priority | Singer SDK Requirement         |
| ------------------------ | -------- | ------------------------------ |
| `_test_connection()`     | High     | Connection testing interface   |
| `_write_record()`        | High     | Standard record writing method |
| `_write_records()`       | High     | Batch record writing method    |
| `.config_class` property | Medium   | Configuration class reference  |
| `.name` property         | Medium   | Target name identifier         |

**Current Non-Standard Implementation**:

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)


# ❌ Custom method - not Singer SDK compliant
def process_singer_message(self, message: dict) -> p.Result[bool]:
    # Custom message processing
    ...
```

**Required Singer SDK Methods**:

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)


# ✅ Standard Singer SDK interface
class FlextOracleTarget(Target):
    name = "target-oracle"
    config_class = FlextOracleTargetSettings

    def _test_connection(self) -> bool:
        """Test connection - Singer SDK requirement."""
        return self._test_connection_impl()

    def _write_record(self, record: Record) -> None:
        """Write single record - Singer SDK requirement."""
        # Convert Record to t.JsonMapping and process

    def _write_records(self, records: List[Record]) -> None:
        """Write batch of records - Singer SDK requirement."""
        # Batch processing implementation
```

## Meltano Integration

### Configuration Schema

```yaml
# meltano.yml target definition
targets:
  - name: target-oracle
    namespace: flext_target_oracle
    pip_url: flext-target-oracle
    settings:
      # Connection settings
      - name: oracle_host
        label: Oracle Host
        kind: string
        description: Oracle database host
      - name: oracle_port
        label: Oracle Port
        kind: integer
        default: 1521
        description: Oracle database port
      - name: oracle_service
        label: Oracle Service
        kind: string
        description: Oracle service name
      - name: oracle_user
        label: Oracle User
        kind: string
        description: Oracle username
      - name: oracle_password
        label: Oracle Password
        kind: password
        secret: true
        description: Oracle password
      - name: default_target_schema
        label: Target Schema
        kind: string
        default: "MELTANO_DATA"
        description: Target schema for tables

      # Performance settings
      - name: batch_size
        label: Batch Size
        kind: integer
        default: 1000
        description: Records per batch
      - name: load_method
        label: Load Method
        kind: options
        options:
          - label: INSERT
            value: INSERT
          - label: MERGE
            value: MERGE
          - label: BULK_INSERT
            value: BULK_INSERT
          - label: BULK_MERGE
            value: BULK_MERGE
        default: INSERT
        description: Data loading strategy
      - name: use_bulk_operations
        label: Use Bulk Operations
        kind: boolean
        default: true
        description: Enable Oracle bulk operations
      - name: connection_timeout
        label: Connection Timeout
        kind: integer
        default: 30
        description: Connection timeout in seconds
```

### Meltano Execution

```bash
# Add target to Meltano project
meltano add target target-oracle

# Configure target
meltano settings target-oracle set oracle_host localhost
meltano settings target-oracle set oracle_service XE
meltano settings target-oracle set oracle_user meltano_user
meltano settings target-oracle set oracle_password secret_password

# Test connection
meltano invoke target-oracle --about
meltano invoke target-oracle --test

# Run ELT pipeline
meltano run tap-csv target-oracle
```

## Data Loading Patterns

### Table Creation Strategy

FLEXT Target Oracle uses a simplified JSON storage approach for flexibility:

```sql
-- Generated table structure
CREATE TABLE "SCHEMA"."STREAM_NAME" (
    "DATA" CLOB,                              -- JSON record data
    "_SDC_EXTRACTED_AT" TIMESTAMP,            -- Singer extraction timestamp
    "_SDC_BATCHED_AT" TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  -- Batch processing time
    "_SDC_SEQUENCE" NUMBER DEFAULT 0          -- Record sequence number
)
```

**Benefits**:

- **Schema Flexibility**: No need for complex schema evolution
- **Fast Implementation**: Minimal DDL operations
- **JSON Querying**: Oracle JSON functions for data access

**Trade-offs**:

- **Storage Efficiency**: Less optimal than normalized tables
- **Query Performance**: May require JSON extraction for complex queries
- **Indexing Limitations**: Limited indexing options on JSON data

### Record Processing Flow

```mermaid
sequenceDiagram
    participant T as Singer Tap
    participant FTO as FLEXT Target Oracle
    participant B as Batch Buffer
    participant O as Oracle Database

    Note over T,O: Schema Processing
    T->>FTO: SCHEMA message
    FTO->>O: CREATE TABLE (if needed)
    O-->>FTO: Table ready
    FTO-->>T: Schema processed

    Note over T,O: Record Processing
    loop For each record
        T->>FTO: RECORD message
        FTO->>B: Add to batch buffer

        alt Batch size reached
            B->>O: INSERT batch
            O-->>B: Batch committed
            B->>B: Clear buffer
        end

        FTO-->>T: Record accepted
    end

    Note over T,O: Finalization
    T->>FTO: End of stream
    FTO->>B: Flush remaining batches
    B->>O: INSERT final records
    O-->>B: Final commit
    FTO-->>T: Statistics
```

### Batch Processing Configuration

Configure current batch settings through the public namespace:

```python
from flext_target_oracle import FlextTargetOracleSettings

runtime_settings = FlextTargetOracleSettings(
    TargetOracle={"batch_size": 1000, "commit_interval": 1000}
)
assert runtime_settings.TargetOracle.batch_size == 1000
```

The following flat-settings sketch is retained from the 2025-08-04 design
record. Its field placement and timeout name are not the current settings API:

```text
# Configure batch processing for optimal performance
settings = FlextOracleTargetSettings(
    # ... connection settings
    batch_size=1000,  # Records per batch
    use_bulk_operations=True,  # Enable Oracle bulk operations
    connection_timeout=60,  # Connection timeout in seconds
)

# Batch processing automatically handles:
# - Buffer management per stream
# - Automatic flushing when batch size reached
# - Final flush on stream completion
# - Error handling and rollback
```

## Performance Optimization

### Batch Size Tuning

| Batch Size | Use Case                     | Performance | Memory Usage |
| ---------- | ---------------------------- | ----------- | ------------ |
| 100-500    | Small datasets, low memory   | Good        | Low          |
| 1000-2000  | Standard workloads           | Optimal     | Medium       |
| 5000-10000 | Large datasets, bulk loading | Best        | High         |

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)

# Performance testing different batch sizes
import time


def benchmark_batch_performance():
    """Benchmark different batch sizes."""
    batch_sizes = [500, 1000, 2000, 5000]
    results = {}

    for batch_size in batch_sizes:
        settings = FlextOracleTargetSettings(batch_size=batch_size)
        target = FlextOracleTarget(settings)

        start_time = time.time()

        # Process test dataset
        process_test_data(target)

        duration = time.time() - start_time
        results[batch_size] = duration

    return results
```

### Oracle-Specific Optimizations

```text
# Oracle performance configuration
settings = FlextOracleTargetSettings(
    # Connection optimization
    connection_timeout=60,
    # Batch optimization
    batch_size=2000,
    use_bulk_operations=True,
    # Load method optimization
    load_method=LoadMethod.BULK_INSERT,  # Fastest for append-only
)

# Additional Oracle features (future implementation)
# - Parallel processing
# - Compression
# - Partitioning
# - Direct path loading
```

## Error Handling and Reliability

### r Error Patterns

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)


# Consistent error handling with r
def process_with_error_handling():
    """Example of proper error handling in Singer context."""
    # Schema processing
    schema_result = target.process_singer_message(schema_msg)
    if schema_result.failure:
        logger.error(f"Schema processing failed: {schema_result.error}")
        # Singer protocol: continue processing or abort based on error type
        return schema_result

    # Record processing with retry logic
    for record_msg in record_messages:
        result = target.process_singer_message(record_msg)
        if result.failure:
            # Decide on retry strategy
            if is_transient_error(result.error):
                result = retry_with_backoff(target.process_singer_message, record_msg)

            if result.failure:
                logger.error(f"Record processing failed: {result.error}")
                # Singer protocol: may skip record or abort entire stream

    # Finalization
    final_result = target.finalize()
    return final_result
```

### Transaction Management

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)


# Current implementation (needs improvement)
def _insert_batch(self, table_name: str, records: list) -> p.Result[bool]:
    """Insert batch with basic error handling."""
    try:
        with self.oracle_api as connected_api:
            # Each record inserted individually (not optimal)
            for _record in records:
                result = connected_api.execute_ddl(sql)  # Should be execute_dml
                if result.failure:
                    return r[bool].fail(f"Insert failed: {result.error}")

        return r[bool].ok(value=True)

    except Exception as e:
        return r[bool].fail(f"Batch insert failed: {e}")


# Improved implementation (needed)
def _insert_batch_improved(self, table_name: str, records: list) -> p.Result[bool]:
    """Insert batch with proper transaction management."""
    try:
        with self.oracle_api as connected_api:
            with connected_api.begin_transaction():  # Explicit transaction
                # True batch insert operation
                result = connected_api.execute_batch_dml(sql, parameters)
                if result.failure:
                    # Transaction automatically rolled back
                    return r[bool].fail(f"Batch insert failed: {result.error}")

                # Commit only on success
                connected_api.commit()

        return r[bool].ok(value=True)

    except Exception as e:
        # Transaction automatically rolled back
        return r[bool].fail(f"Batch insert failed: {e}")
```

## Testing Singer Integration

### Unit Testing Singer Messages

The following custom-target test sketch is retained from the 2025-08-04 design
record. `FlextOracleTarget` and `process_singer_message` are not the current
package-root API. Use the public facade and provisioned native fixtures for new
tests, preserving the schema, record, state, and invalid-input behaviors intended here.

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)

import pytest

from flext_target_oracle import FlextOracleTarget


class TestSingerIntegration:
    """Test Singer protocol compliance."""

    @pytest.fixture
    def target(self, sample_config):
        return FlextOracleTarget(sample_config)

    def test_schema_message_processing(self, target):
        """Test SCHEMA message handling."""
        schema_msg = {
            "type": "SCHEMA",
            c.ProcessingMode.STREAM: "test_stream",
            "schema": {"type": "object", "properties": {"id": {"type": "integer"}}},
        }

        result = target.process_singer_message(schema_msg)
        tm.ok(result.success)

    def test_record_message_processing(self, target):
        """Test RECORD message handling."""
        record_msg = {
            "type": "RECORD",
            c.ProcessingMode.STREAM: "test_stream",
            "record": {"id": 1, "name": "Test"},
        }

        result = target.process_singer_message(record_msg)
        tm.ok(result.success)

    def test_state_message_processing(self, target):
        """Test STATE message handling."""
        state_msg = {
            "type": "STATE",
            "value": {"bookmarks": {"test_stream": {"last_id": 100}}},
        }

        result = target.process_singer_message(state_msg)
        tm.ok(result.success)

    def test_invalid_message_handling(self, target):
        """Test invalid message handling."""
        invalid_msg = {"type": "INVALID"}

        result = target.process_singer_message(invalid_msg)
        tm.fail(result)
        assert "Unknown message type" in result.error
```

### Integration Testing with Singer Ecosystem

```text
from __future__ import annotations

from collections.abc import (
    Iterable,
    Iterator,
    Mapping,
    MutableMapping,
    MutableSequence,
    Sequence,
)

# Test with actual Singer tap output ()
import json


def test_singer_tap_integration():
    """Test integration with actual Singer tap."""
    # Run Singer tap to generate messages
    process = create_subprocess_exec(
        "tap-csv",
        "--config",
        "tap_config.json",
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )

    target = FlextOracleTarget(settings)

    tm.not_none(process.stdout)
    for raw_line in process.stdout:
        try:
            line = raw_line.decode().strip()
            if not line:
                continue
            message = json.loads(line)
            result = target.process_singer_message(message)
            if result.failure:
                u.Cli.print(f"Message processing failed: {result.error}")
                break
        except json.JSONDecodeError:
            continue

    # Finalize processing
    final_result = target.finalize()
    assert final_result.success

    process.wait()
```

## Compliance Roadmap

### Version 0.9.9 Requirements

- [ ] **Implement missing Singer SDK methods**
  - [ ] `_test_connection()`
  - [ ] `_write_record()`
  - [ ] `_write_records()`
- [ ] **Fix SQL injection vulnerabilities**
- [ ] **Add direct Singer SDK dependency**
- [ ] **Complete transaction management**
- [ ] **Add schema evolution support**

### Version 1.1.0 Enhancements

- [ ] **Performance optimizations**
  - [ ] True Oracle bulk operations
  - [ ] Parallel processing
  - [ ] Connection pooling optimization
- [ ] **Advanced Oracle features**
  - [ ] Compression support
  - [ ] Partitioning support
  - [ ] Direct path loading

### Version 1.2.0 Advanced Features

- [ ] **Schema evolution**
  - [ ] ALTER TABLE operations
  - [ ] Column mapping and transformation
  - [ ] Data type evolution
- [ ] **Advanced error handling**
  - [ ] Dead letter queues
  - [ ] Retry policies
  - [ ] Circuit breaker patterns

---

**Document Version**: 1.1 · **Reviewed**: 2026-11-28 ·
Marlon Costa <marlon.costa@datacosmos.com.br>.

**Singer Specification**:
[hub.meltano.com/singer/spec](https://hub.meltano.com/singer/spec).

Historical metadata: version 1.0 was last updated on 2025-08-04 and recorded
2025-08-11 as its next-review date.
