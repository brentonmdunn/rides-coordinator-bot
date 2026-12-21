import logging

import discord
from discord.ext.commands import Bot

from ridebot.repositories.message_schedule_repository import MessageScheduleRepository
from ridebot.services.ask_rides_schedule_service import AskRidesScheduleService
from ridebot.services.driver_service import DriverService
from ridebot.services.fellowship_season_service import FellowshipSeasonService
from ridebot.services.ride_events_service import RideEventsService
from ridebot.utils.time_helpers import get_next_date_obj
from shared.core.database import AsyncSessionLocal
from shared.core.enums import (
    AnnouncementKind,
    AskRidesMessageType,
    ChannelIds,
    DaysOfWeek,
    FeatureFlagNames,
    FellowshipSeason,
    JobName,
)
from shared.core.error_reporter import send_error_to_discord
from shared.core.logger import log_job
from shared.utils.channels import resolve_channel_id
from shared.utils.checks import feature_flag_enabled

logger = logging.getLogger(__name__)


async def _ask_drivers_template(
    bot: Bot,
    message: str,
    emojis: list[str],
    channel_id=ChannelIds.SERVING__DRIVER_CHAT_WOOOOO,
    *,
    message_type: AskRidesMessageType | None = None,
) -> discord.Message | None:
    channel_id = resolve_channel_id(channel_id)
    raw_channel = bot.get_channel(channel_id)
    if not isinstance(raw_channel, discord.TextChannel):
        logger.warning(f"Channel not found with ID: {channel_id}")
        return None
    channel: discord.TextChannel = raw_channel

    event = None
    if message_type is not None:
        day = (
            DaysOfWeek.SUNDAY
            if message_type == AskRidesMessageType.SUNDAY_SERVICE
            else (
                DaysOfWeek.WEDNESDAY
                if message_type == AskRidesMessageType.WEDNESDAY_FELLOWSHIP
                else DaysOfWeek.FRIDAY
            )
        )
        event = await RideEventsService.ensure_event(
            guild_id=str(channel.guild.id),
            message_type=message_type,
            event_date=get_next_date_obj(day),
        )

    try:
        sent_message = await channel.send(
            message, allowed_mentions=discord.AllowedMentions(roles=True)
        )
        if event is not None:
            await RideEventsService.bind_announcement(
                event_id=event.id,
                channel_id=str(channel_id),
                message_id=str(sent_message.id),
                signup_emojis=emojis,
                kind=AnnouncementKind.DRIVER,
            )
        for emoji in emojis:
            await sent_message.add_reaction(emoji)
        return sent_message
    except discord.HTTPException as e:
        logger.exception(f"Failed to send message to channel {channel_id}")
        await send_error_to_discord(
            f"**Error** in `_ask_drivers_template` for channel {channel_id}", error=e
        )
        return None


@log_job
@feature_flag_enabled(FeatureFlagNames.ASK_FRIDAY_DRIVERS_JOB)
async def run_ask_drivers_fri(bot: Bot, channel_id=ChannelIds.SERVING__DRIVER_CHAT_WOOOOO):
    """
    Send the Friday driver ask message to the driver chat channel.

    Skips sending if the Friday job is currently paused or the fellowship
    season is not Friday.
    """
    send_day_of_week = await AskRidesScheduleService.get_send_day_for_job(JobName.FRIDAY)
    season = await FellowshipSeasonService.get_season()
    if season != FellowshipSeason.FRIDAY:
        logger.info("Blocking run_ask_drivers_fri - fellowship season is %s", season)
        return

    async with AsyncSessionLocal() as session:
        paused = await MessageScheduleRepository.is_job_paused(
            session, JobName.FRIDAY, send_day_of_week
        )
    if paused:
        logger.info("Blocking run_ask_drivers_fri - job is paused")
        return

    driver_service = DriverService()
    emojis = driver_service.get_emojis(DaysOfWeek.FRIDAY)
    message = driver_service.format_message("Friday felly")
    await _ask_drivers_template(
        bot, message, emojis, channel_id, message_type=AskRidesMessageType.FRIDAY_FELLOWSHIP
    )


@log_job
@feature_flag_enabled(FeatureFlagNames.ASK_SUNDAY_DRIVERS_JOB)
async def run_ask_drivers_sun(bot: Bot, channel_id=ChannelIds.SERVING__DRIVER_CHAT_WOOOOO):
    """
    Send the Sunday driver ask message to the driver chat channel.

    Skips sending if the Sunday job is paused or the ask-rides window is not active.
    """
    send_day_of_week = await AskRidesScheduleService.get_send_day_for_job(JobName.SUNDAY)
    async with AsyncSessionLocal() as session:
        paused = await MessageScheduleRepository.is_job_paused(
            session, JobName.SUNDAY, send_day_of_week
        )
    if paused:
        logger.info("Blocking run_ask_drivers_sun - job is paused")
        return

    from ridebot.jobs.ask_rides import _should_send_ask_rides_sun

    if not await _should_send_ask_rides_sun():
        logger.info("Blocking run_ask_drivers_sun - blocked by _should_send_ask_rides_sun()")
        return

    driver_service = DriverService()
    emojis = driver_service.get_emojis(DaysOfWeek.SUNDAY)
    message = driver_service.format_message("Sunday service")
    await _ask_drivers_template(
        bot, message, emojis, channel_id, message_type=AskRidesMessageType.SUNDAY_SERVICE
    )


@log_job
@feature_flag_enabled(FeatureFlagNames.ASK_WEDNESDAY_DRIVERS_JOB)
async def run_ask_drivers_wed(bot: Bot, channel_id=ChannelIds.SERVING__DRIVER_CHAT_WOOOOO):
    """
    Send the Wednesday driver ask message to the driver chat channel.

    Skips sending if the Wednesday job is currently paused or the fellowship
    season is not Wednesday.
    """
    send_day_of_week = await AskRidesScheduleService.get_send_day_for_job(JobName.WEDNESDAY)
    season = await FellowshipSeasonService.get_season()
    if season != FellowshipSeason.WEDNESDAY:
        logger.info("Blocking run_ask_drivers_wed - fellowship season is %s", season)
        return

    async with AsyncSessionLocal() as session:
        paused = await MessageScheduleRepository.is_job_paused(
            session, JobName.WEDNESDAY, send_day_of_week
        )
    if paused:
        logger.info("Blocking run_ask_drivers_wed - job is paused")
        return

    driver_service = DriverService()
    emojis = driver_service.get_emojis(DaysOfWeek.FRIDAY)
    message = driver_service.format_message("Wednesday felly")
    await _ask_drivers_template(
        bot, message, emojis, channel_id, message_type=AskRidesMessageType.WEDNESDAY_FELLOWSHIP
    )
