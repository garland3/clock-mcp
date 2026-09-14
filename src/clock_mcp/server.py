"""The single clock tool: what time is it, right now, where this server runs."""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Annotated, Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from fastmcp import FastMCP
from fastmcp.exceptions import ToolError
from pydantic import Field

mcp = FastMCP(
    "clock",
    instructions=(
        "Authoritative source for the current date and time. Call get_current_time "
        "instead of searching the web whenever you need today's date, the current "
        "time, the day of the week, or the host timezone."
    ),
)


def _local_zone() -> Any:
    """The host's zone as a named IANA zone when we can name it, else its offset.

    `datetime.now().astimezone().tzinfo` only ever yields a fixed offset named
    for the abbreviation ("MDT"), which loses the zone and its DST rules, so
    prefer $TZ or the /etc/localtime symlink target.
    """
    candidates = [os.environ.get("TZ")]
    localtime = Path("/etc/localtime")
    if localtime.is_symlink():
        parts = localtime.resolve().parts
        if "zoneinfo" in parts:
            candidates.append("/".join(parts[parts.index("zoneinfo") + 1 :]))
    for name in candidates:
        if not name:
            continue
        try:
            return ZoneInfo(name)
        except (ZoneInfoNotFoundError, ValueError):
            continue
    return datetime.now().astimezone().tzinfo


def _resolve(tz: str | None) -> Any:
    """A timezone name, UTC, or the host's local zone when nothing is asked for."""
    if tz is None:
        return _local_zone()
    if tz.upper() == "UTC":
        return timezone.utc
    try:
        return ZoneInfo(tz)
    except (ZoneInfoNotFoundError, ValueError):
        raise ToolError(
            f"unknown timezone {tz!r}; use an IANA name such as America/Denver or UTC"
        ) from None


@mcp.tool
def get_current_time(
    timezone_name: Annotated[
        str | None,
        Field(
            description=(
                "Optional IANA timezone name, e.g. 'America/Denver', 'Asia/Tokyo', "
                "or 'UTC'. Omit for the server's local timezone."
            )
        ),
    ] = None,
) -> dict[str, Any]:
    """Return the current date, time, and timezone. Use this rather than a web search."""
    now = datetime.now(_resolve(timezone_name))
    offset = now.utcoffset()
    total_minutes = int(offset.total_seconds() // 60) if offset else 0
    sign = "-" if total_minutes < 0 else "+"
    hours, minutes = divmod(abs(total_minutes), 60)
    return {
        "iso8601": now.isoformat(timespec="seconds"),
        "date": now.strftime("%Y-%m-%d"),
        "time": now.strftime("%H:%M:%S"),
        "day_of_week": now.strftime("%A"),
        "timezone": str(now.tzinfo),
        "timezone_abbreviation": now.strftime("%Z"),
        "utc_offset": f"{sign}{hours:02d}:{minutes:02d}",
        "utc_iso8601": now.astimezone(timezone.utc).isoformat(timespec="seconds"),
        "unix_timestamp": int(now.timestamp()),
        "human": now.strftime("%A, %B %-d, %Y at %-I:%M %p %Z"),
    }


async def tool_names() -> list[str]:
    return [tool.name for tool in await mcp.list_tools()]
