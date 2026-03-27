import pytest

from app.mcp.server import analyze_db_health, connector


@pytest.mark.asyncio
async def test_analyze_db_health():
    # ✅ connect DB before test
    await connector.connect()

    result = await analyze_db_health()

    assert "context" in result
    assert "signals" in result

    # ✅ cleanup
    await connector.disconnect()