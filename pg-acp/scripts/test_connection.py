#!/usr/bin/env python3
"""Test PostgreSQL connection"""

import asyncio
import sys
from pathlib import Path

# Add root directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app.core.config import Config
from app.connectors.postgres import PostgresConnector


async def test_connection():
    print("\n🔍 Testing PostgreSQL connection...\n")

    print(f"Host      : {Config.PG_HOST}:{Config.PG_PORT}")
    print(f"Database  : {Config.PG_DATABASE}")
    print(f"User      : {Config.PG_USER}")
    print("-" * 40)

    connector = PostgresConnector()

    try:
        await connector.connect()
        print("✓ Connected successfully")

        result = await connector.fetch_one("SELECT version()")
        print(f"✓ PostgreSQL version:\n{result['version']}\n")

        health = await connector.health_check()
        print(f"✓ Health check: {'OK' if health else 'FAILED'}")

        stats = await connector.get_connection_stats()
        print(f"✓ Pool stats: {stats}")

        await connector.disconnect()
        print("✓ Disconnected successfully\n")

    except Exception as e:
        print(f"\n✗ Connection failed: {e}\n")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(test_connection())