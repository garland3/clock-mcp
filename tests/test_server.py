from datetime import datetime, timezone

import pytest
from fastmcp.exceptions import ToolError

from clock_mcp.server import get_current_time, tool_names

fn = get_current_time


def test_exposes_exactly_one_tool():
    import asyncio

    assert asyncio.run(tool_names()) == ["get_current_time"]


def test_utc_fields_are_consistent():
    result = fn("UTC")
    assert result["utc_offset"] == "+00:00"
    assert result["iso8601"] == result["utc_iso8601"]
    assert result["date"] in result["iso8601"]
    parsed = datetime.fromisoformat(result["utc_iso8601"])
    assert abs((parsed - datetime.now(timezone.utc)).total_seconds()) < 60


def test_named_zone_matches_the_same_instant():
    denver = fn("America/Denver")
    utc = fn("UTC")
    assert denver["timezone"] == "America/Denver"
    assert denver["utc_offset"] in {"-06:00", "-07:00"}
    assert abs(denver["unix_timestamp"] - utc["unix_timestamp"]) < 5


def test_default_is_the_host_local_zone():
    result = fn()
    assert result["timezone"]
    assert result["day_of_week"] == datetime.now().astimezone().strftime("%A")


def test_unknown_zone_is_a_tool_error():
    with pytest.raises(ToolError):
        fn("Mars/Olympus_Mons")
