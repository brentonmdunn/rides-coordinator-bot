"""
Database configuration and initialization.

This module handles the database connection, session creation, and initialization routines.
"""

import logging
import os
import re
import sys

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from shared.core.base import Base
from shared.core.enums import AccountRoles, FeatureFlagNames, JobName
from shared.core.models import FeatureFlags, MessageSchedulePause, UserAccount

logger = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./db/bot.db")

database_url = make_url(DATABASE_URL)
pool_options = {}
if (
    database_url.get_backend_name() == "sqlite"
    and database_url.database not in (None, "", ":memory:")
    and database_url.query.get("mode") != "memory"
):
    pool_options = {"pool_size": 2, "max_overflow": 3}

engine = create_async_engine(
    DATABASE_URL,
    echo=False,
    pool_pre_ping=True,
    pool_recycle=3600,
    **pool_options,
)
AsyncSessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)

APP_ENV = os.getenv("APP_ENV", "local")

EMAIL_RE = re.compile(r"^[^\s@]+@[^\s@]+\.[^\s@]+$")


async def init_db():
    """Initializes the database by creating all tables defined in the metadata."""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


async def seed_feature_flags(session: AsyncSession):
    """
    Ensures that all feature flags defined in the enum exist in the database.

    If a flag doesn't exist, it's created with a default 'disabled' state.

    Args:
        session: The database session to use for querying and adding flags.
    """
    for flag_name in FeatureFlagNames:
        result = await session.execute(
            select(FeatureFlags).where(FeatureFlags.feature == flag_name.value)
        )
        existing_flag = result.scalars().first()

        if not existing_flag:
            new_flag = FeatureFlags(feature=flag_name.value)  # `enabled` defaults to False
            session.add(new_flag)
            logger.info(f"🚩 Created feature flag '{flag_name.value}' (disabled by default).")

    await session.commit()


async def seed_message_schedule_pauses(session: AsyncSession):
    """
    Ensures that all message schedule pause rows exist in the database.

    If a row doesn't exist for a job, it's created with a default un-paused state.

    Args:
        session: The database session to use for querying and adding rows.
    """
    for job_name in JobName:
        result = await session.execute(
            select(MessageSchedulePause).where(MessageSchedulePause.job_name == job_name)
        )
        existing = result.scalars().first()

        if not existing:
            new_pause = MessageSchedulePause(job_name=job_name, is_paused=False)
            session.add(new_pause)
            logger.info(f"⏸️ Created message schedule pause for '{job_name}' (active by default).")

    await session.commit()


async def seed_admin_accounts(session: AsyncSession):
    """
    Seeds admin accounts from the ADMIN_EMAILS environment variable.

    Also seeds dev@example.com as admin in local environments.
    If an email already exists, its role is updated to admin.

    Args:
        session: The database session to use for querying and upserting accounts.
    """
    admin_emails = {e.strip() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}

    if APP_ENV == "local":
        admin_emails.add("dev@example.com")

    for email in admin_emails:
        if not EMAIL_RE.match(email):
            logger.error(f"Invalid email in ADMIN_EMAILS: {email!r} — fix the env var and restart")
            sys.exit(1)
        result = await session.execute(select(UserAccount).where(UserAccount.email == email))
        existing = result.scalars().first()

        if existing:
            if existing.role != AccountRoles.ADMIN:
                existing.role = AccountRoles.ADMIN
                logger.info(f"👤 Updated '{email}' to admin role.")
        else:
            account = UserAccount(email=email, role=AccountRoles.ADMIN)
            session.add(account)
            logger.info(f"👤 Seeded admin account for '{email}'.")

    await session.commit()


async def seed_bypass_account(session: AsyncSession) -> None:
    """Seeds the emergency bypass account if BYPASS_DISCORD=true."""
    if os.getenv("BYPASS_DISCORD", "").lower() != "true":
        return

    email = os.getenv("BYPASS_EMAIL", "bypass-emergency@local")
    result = await session.execute(select(UserAccount).where(UserAccount.email == email))
    existing = result.scalars().first()

    if existing:
        if existing.role != AccountRoles.RIDE_COORDINATOR:
            existing.role = AccountRoles.RIDE_COORDINATOR
            logger.info(f"👤 Updated bypass account '{email}' to ride_coordinator role.")
    else:
        account = UserAccount(email=email, role=AccountRoles.RIDE_COORDINATOR)
        session.add(account)
        logger.info(f"👤 Seeded bypass account '{email}' with ride_coordinator role.")

    await session.commit()
