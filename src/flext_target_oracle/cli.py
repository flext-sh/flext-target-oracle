"""Console entry point of target-oracle.

Copyright (c) 2026 FLEXT Team. All rights reserved.
SPDX-License-Identifier: MIT
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from flext_target_oracle import FlextTargetOracleService

if TYPE_CHECKING:
    from collections.abc import Sequence


def main(args: Sequence[str] | None = None) -> int:
    """Run the command of the target base: ``target-oracle [--config FILE]``.

    Args:
        args: Command-line tokens; ``sys.argv[1:]`` when omitted.

    Returns:
        The exit code: 0 stored, 1 failed, 2 wrong usage.

    """
    exit_code: int = FlextTargetOracleService().cli_main(args)
    return exit_code


__all__: list[str] = ["main"]
