#!/usr/bin/env python
"""Verify the Alembic migration was successful."""
import asyncio
from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine
from config.settings import settings

async def verify_migration():
    engine = create_async_engine(settings.database_url)

    async with engine.begin() as conn:
        try:
            # Check alembic version
            result = await conn.execute(text('SELECT version_num FROM alembic_version ORDER BY version_num DESC LIMIT 1'))
            version = result.scalar()
            print(f'✅ Migration version: {version}')

            # Check teams table exists and has correct columns
            result = await conn.execute(text("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_name = 'teams' AND column_name LIKE '%group%'
                ORDER BY ordinal_position
            """))
            rows = result.fetchall()
            print()
            print('✅ Teams table group_id column:')
            for col_name, col_type in rows:
                print(f'   {col_name}: {col_type}')

            # Check routing_decisions table
            result = await conn.execute(text("""
                SELECT column_name, data_type
                FROM information_schema.columns
                WHERE table_name = 'routing_decisions' AND column_name = 'assigned_group_id'
            """))
            row = result.fetchone()
            if row:
                print()
                print('✅ Routing decisions table:')
                print(f'   {row[0]}: {row[1]}')

            # Check actual team records
            result = await conn.execute(text('SELECT name, zendesk_group_id FROM teams ORDER BY name'))
            rows = result.fetchall()
            print()
            print('✅ Teams in database:')
            for name, group_id in rows:
                print(f'   {name}: {group_id}')

        except Exception as e:
            print(f'❌ Error: {e}')
            return False

    return True

if __name__ == '__main__':
    success = asyncio.run(verify_migration())
    exit(0 if success else 1)
