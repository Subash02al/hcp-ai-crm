import asyncio
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy import text

DATABASE_URL = "postgresql+asyncpg://postgres:123@localhost:5432/hcp_crm"

async def main():
    engine = create_async_engine(DATABASE_URL)
    async with engine.begin() as conn:
        await conn.execute(text("ALTER TABLE interaction_logs ADD COLUMN IF NOT EXISTS follow_up_time VARCHAR(20)"))
        print("Column added successfully!")

asyncio.run(main())
