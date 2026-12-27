"""Exercise recovery and persistence of existing ride signup behavior."""

from datetime import UTC, date, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, Mock

import discord
import httpx
import pytest

from ridebot.services import ride_event_sync_service
from ridebot.services import ride_events_service as module
from ridebot.services.late_reaction_windows_service import DEFAULT_LATE_REACTION_WINDOWS
from ridebot.services.ride_event_sync_service import RideEventSyncService, legacy_event_date
from ridebot.services.ride_events_service import RideEventsService
from shared.core.enums import AskRidesMessageType, ChannelIds
from shared.core.models import Locations
from tests.unit.test_ride_events import OBSERVED, api_app, choice, record, register


@pytest.fixture(name="store")
def _store(ride_event_store):
    return ride_event_store


@pytest.mark.asyncio
async def test_clear_fences_snapshot_and_deleted_source_cannot_resurrect(store):
    ride = await register()
    await record()
    cleared_at = OBSERVED + timedelta(seconds=5)
    await RideEventsService.clear_reactions(message_id="456", observed_at=cleared_at)
    await RideEventsService.reconcile(message_id="456", choices=[choice("2")], observed_at=OBSERVED)
    assert (await RideEventsService.workflow(ride.id))[1] == []
    await record(observed_at=cleared_at + timedelta(seconds=1))
    await RideEventsService.clear_reactions(
        message_id="456", observed_at=cleared_at + timedelta(seconds=2), deleted=True
    )
    await RideEventsService.reconcile(
        message_id="456", choices=[choice()], observed_at=cleared_at + timedelta(seconds=3)
    )
    assert (await RideEventsService.workflow(ride.id))[1] == []
    detail = await RideEventsService.get_event(ride.id)
    assert detail[0].id == ride.id
    assert detail[1][0].deleted_at is not None
    assert (await RideEventsService.workflow(ride.id))[-1]["is_stale"]


@pytest.mark.asyncio
async def test_complete_empty_snapshot_rejects_delayed_unknown_add(store):
    await register()
    await RideEventsService.reconcile(
        message_id="456", choices=[], observed_at=OBSERVED + timedelta(seconds=5)
    )
    assert not await record(selection=choice("new"), observed_at=OBSERVED)


@pytest.mark.asyncio
async def test_cleared_emoji_preserves_other_choice(store):
    ride = await register()
    await record()
    await record(selection=choice(emoji="🏠"))
    await RideEventsService.clear_reactions(
        message_id="456", emoji="🍔", observed_at=OBSERVED + timedelta(seconds=1)
    )
    assert [row.emoji for row, _ in (await RideEventsService.get_event(ride.id))[2]] == ["🏠"]


@pytest.mark.asyncio
async def test_conflicting_return_reactions_require_review(store):
    ride = await register()
    await record(selection=choice(emoji="🍔"))
    await record(selection=choice(emoji="🏠"))
    request = (await RideEventsService.workflow(ride.id))[1][0]
    assert request.return_preference == "custom"
    assert request.needs_review

    await record(
        selection=choice(emoji="🏠"), active=False, observed_at=OBSERVED + timedelta(seconds=1)
    )
    request = (await RideEventsService.workflow(ride.id))[1][0]
    assert request.return_preference == "lunch"
    assert not request.needs_review


@pytest.mark.asyncio
async def test_custom_request_survives_reaction_removal_and_manual_rider_needs_no_discord(store):
    ride = await register()
    await record()
    await RideEventsService.save_custom_request(
        message_id="456", discord_user_id="1", name="Alice", text="Return early"
    )
    await record(active=False, observed_at=OBSERVED + timedelta(seconds=1))
    manual = await RideEventsService.save_request(
        event_id=ride.id, name="Guest", location="ERC", return_preference="home"
    )
    requests = (await RideEventsService.workflow(ride.id))[1]
    assert {r.name for r in requests} == {"Alice", "Guest"}
    assert next(r for r in requests if r.discord_user_id).details == "Return early"
    assert manual.discord_user_id is None
    assert manual.identity_key.startswith("manual:")


@pytest.mark.asyncio
async def test_pickups_join_ids_and_exclude_class_only_on_outbound_leg(store):
    service = await register()
    await record(selection=choice("1", "renamed"))
    await record(selection=choice("2", "another"))
    async with store() as session, session.begin():
        session.add_all(
            [
                Locations(
                    name="Alice", discord_user_id="1", discord_username="old", location="ERC"
                ),
                Locations(
                    name="Bob", discord_user_id="2", discord_username="another", location="Revelle"
                ),
            ]
        )
    school = await RideEventsService.ensure_event(
        guild_id="123", message_type=AskRidesMessageType.SUNDAY_CLASS, event_date=service.event_date
    )
    await RideEventsService.bind_announcement(
        event_id=school.id, channel_id="789", message_id="457", signup_emojis=["📖"]
    )
    await record(message_id="457", selection=choice("1", "renamed", "📖"))
    locations, reacted, found, _, _ = await RideEventsService.pickup_data(event_id=service.id)
    assert locations == {"Revelle": [("Bob", "another")]}
    assert reacted == found == {"another"}
    from shared.core.enums import RideOption

    returning = await RideEventsService.pickup_data(
        event_id=service.id, option=RideOption.SUNDAY_DROPOFF_LUNCH
    )
    assert {name for people in returning[0].values() for name, _ in people} == {"Alice", "Bob"}


@pytest.mark.asyncio
async def test_failed_snapshot_retains_choices_and_exposes_error(store):
    ride = await register()
    await record()
    channel = Mock(spec=discord.TextChannel)
    channel.fetch_message = AsyncMock(side_effect=OSError("offline"))
    bot = Mock()
    bot.get_channel.return_value = channel
    announcement = (await RideEventsService.get_event(ride.id))[1][0]
    assert not await RideEventSyncService(bot).reconcile_announcement(announcement)
    workflow = await RideEventsService.workflow(ride.id)
    assert len(workflow[1]) == 1
    assert workflow[-1]["is_stale"]
    assert workflow[-1]["errors"]


@pytest.mark.asyncio
async def test_snapshot_filters_bots_and_incomplete_iterator_never_clears(store):
    ride = await register()
    await record()

    async def users():
        yield SimpleNamespace(id=2, name="human", display_name="Human", bot=False)
        yield SimpleNamespace(id=3, name="bot", display_name="Bot", bot=True)

    channel = Mock(spec=discord.TextChannel)
    reaction = SimpleNamespace(emoji="🍔", users=users)
    channel.fetch_message = AsyncMock(return_value=SimpleNamespace(reactions=[reaction]))
    bot = Mock()
    bot.get_channel.return_value = channel
    announcement = (await RideEventsService.get_event(ride.id))[1][0]
    adapter = RideEventSyncService(bot)
    assert await adapter.reconcile_announcement(announcement)
    assert [r.discord_user_id for r in (await RideEventsService.workflow(ride.id))[1]] == ["2"]

    async def broken():
        yield SimpleNamespace(id=4, name="partial", display_name="Partial", bot=False)
        raise OSError("Incomplete response")

    reaction.users = broken
    assert not await adapter.reconcile_announcement(announcement)
    assert [r.discord_user_id for r in (await RideEventsService.workflow(ride.id))[1]] == ["2"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("kind", "event_date", "reconnected_at"),
    [
        (
            AskRidesMessageType.FRIDAY_FELLOWSHIP,
            date(2026, 10, 23),
            datetime(2026, 10, 24, 3, tzinfo=UTC),
        ),
        (
            AskRidesMessageType.SUNDAY_SERVICE,
            date(2026, 10, 25),
            datetime(2026, 10, 25, 18, tzinfo=UTC),
        ),
    ],
)
async def test_catchup_reports_missed_late_changes_once(
    store, monkeypatch, kind, event_date, reconnected_at
):
    class Clock(datetime):
        @classmethod
        def now(cls, tz=None):
            return reconnected_at.astimezone(tz)

    monkeypatch.setattr(ride_event_sync_service, "datetime", Clock)
    ride = await RideEventsService.ensure_event(
        guild_id="123", message_type=kind, event_date=event_date
    )
    source_id = int(ChannelIds.REFERENCES__RIDES_ANNOUNCEMENTS)
    await RideEventsService.bind_announcement(
        event_id=ride.id, channel_id=str(source_id), message_id="456", signup_emojis=["🍔"]
    )
    await RideEventsService.reconcile(message_id="456", choices=[choice()], observed_at=OBSERVED)
    await record(selection=choice("3"), observed_at=reconnected_at - timedelta(seconds=1))
    announcement = (await RideEventsService.get_event(ride.id))[1][0]
    monkeypatch.setattr(RideEventsService, "sync_targets", AsyncMock(return_value=[announcement]))

    async def users():
        for user_id in (2, 3):
            yield SimpleNamespace(id=user_id, name="user", display_name="User", bot=False)

    source = Mock(spec=discord.TextChannel)
    jump_url = f"https://discord.com/channels/123/{source_id}/456"
    source.fetch_message = AsyncMock(
        return_value=SimpleNamespace(
            jump_url=jump_url, reactions=[SimpleNamespace(emoji="🍔", users=users)]
        )
    )
    coordinators = Mock(spec=discord.TextChannel)
    bot = Mock()
    bot.get_channel.side_effect = (
        lambda channel_id: source if channel_id == source_id else coordinators
    )
    adapter = RideEventSyncService(bot)
    monkeypatch.setattr(
        adapter, "_late_windows", AsyncMock(return_value=DEFAULT_LATE_REACTION_WINDOWS)
    )
    monkeypatch.setattr(adapter, "discover_current", AsyncMock())
    await adapter.run(discover=True, notify=True)
    await adapter.run(notify=True)

    coordinators.send.assert_awaited_once()
    notice = coordinators.send.await_args.args[0]
    assert jump_url in notice
    assert "Added 🍔 <@2>" in notice
    assert "Removed 🍔 <@1>" in notice
    assert "<@3>" not in notice
    assert coordinators.send.await_args.kwargs["allowed_mentions"].to_dict() == {"parse": []}


def test_legacy_dates_are_explicit_unambiguous_and_year_safe():
    created = datetime(2026, 12, 30, 19, tzinfo=UTC)
    assert legacy_event_date("Sunday 1/3", created, 6) == date(2027, 1, 3)
    assert legacy_event_date("Sunday rides", created, 6) is None
    assert legacy_event_date("1/3 or 1/10", created, 6) is None
    assert legacy_event_date("2/30", created, 6) is None


@pytest.mark.asyncio
async def test_event_api_does_not_expose_deferred_coordination_features(store):
    ride = await register()
    async with httpx.AsyncClient(
        transport=httpx.ASGITransport(app=api_app()), base_url="http://test"
    ) as client:
        for path, method in [
            ("requests", client.post),
            ("driver-offers/99", client.put),
            ("assignments", client.put),
        ]:
            assert (await method(f"/api/ride-events/{ride.id}/{path}", json={})).status_code == 404
        detail = (await client.get(f"/api/ride-events/{ride.id}")).json()
        assert "assignments" not in detail
        assert "driver_offers" not in detail


@pytest.mark.asyncio
async def test_existing_grouping_message_sync_still_marks_database_riders_covered(
    store, monkeypatch
):
    from ridebot.services import ride_coverage_service as coverage_module
    from ridebot.services.ride_coverage_service import RideCoverageService
    from shared.core.enums import ChannelIds

    monkeypatch.setattr(module, "get_current_cycle_start", lambda: OBSERVED - timedelta(days=2))
    monkeypatch.setattr(coverage_module, "AsyncSessionLocal", store)
    monkeypatch.setattr(coverage_module, "get_last_sunday", lambda: OBSERVED - timedelta(days=3))
    monkeypatch.setattr(
        coverage_module, "get_coverage_message_lookup_start", lambda _: OBSERVED - timedelta(days=1)
    )
    monkeypatch.setattr(coverage_module, "is_message_in_any_coverage_lookup_window", lambda _: True)
    ride = await register()
    channel_id = int(ChannelIds.REFERENCES__RIDES_ANNOUNCEMENTS)
    await RideEventsService.bind_announcement(
        event_id=ride.id, channel_id=str(channel_id), message_id="900", signup_emojis=["🍔"]
    )
    await record(message_id="900")
    await record(message_id="900", selection=choice("2", "bob"))
    passenger = MagicMock(id=1)
    passenger.__str__.return_value = "alice"
    message = SimpleNamespace(
        id=901,
        channel=SimpleNamespace(id=channel_id),
        content="Bob drive: <@1>",
        mentions=[passenger],
        author=SimpleNamespace(bot=False),
        created_at=OBSERVED,
    )

    async def history(**kwargs):
        yield message

    channel = SimpleNamespace(name="rides", history=history)
    bot = Mock()
    bot.get_channel.return_value = channel
    result = await RideCoverageService(bot).sync_ride_coverage()
    assert result["entries_added"] == 1
    # Reading the existing coverage page needs no Discord client or new plan editor.
    summary = await RideCoverageService(None).get_coverage_summary("sunday")
    assert summary["total"] == 2
    assert summary["assigned"] == 1
    assert summary["users"] == [
        {"discord_username": "bob", "has_ride": False},
        {"discord_username": "alice", "has_ride": True},
    ]


@pytest.mark.asyncio
async def test_missing_member_cache_still_persists_add_and_remove(store):
    from ridebot.cogs.reactions import Reactions

    ride = await register()
    bot = Mock()
    guild = Mock()
    guild.get_member.return_value = None
    bot.get_guild.return_value = guild
    bot.get_channel.return_value = Mock(spec=discord.TextChannel)
    cog = Reactions(bot, Mock(), Mock())
    payload = SimpleNamespace(guild_id=123, channel_id=789, message_id=456, user_id=1, emoji="🍔")
    await cog._handle_reaction_add(payload)
    assert (await RideEventsService.workflow(ride.id))[1][0].discord_user_id == "1"
    await cog._handle_reaction_remove(payload)
    assert (await RideEventsService.workflow(ride.id))[1] == []


@pytest.mark.asyncio
async def test_reconnect_failure_is_retried_and_overlapping_triggers_are_coalesced():
    import asyncio

    from ridebot.cogs.ride_event_sync import RideEventSync

    bot = Mock()
    bot.is_ready.return_value = True
    cog = RideEventSync(bot)
    cog.reconcile.is_running = Mock(return_value=True)
    cog.service = Mock()
    cog.service.run = AsyncMock(return_value=False)
    await cog.run_sync()
    assert cog.needs_discovery
    started, release = asyncio.Event(), asyncio.Event()

    async def run(**kwargs):
        started.set()
        await release.wait()
        return True

    cog.service.run = AsyncMock(side_effect=run)
    first = asyncio.create_task(cog.on_ready())
    await started.wait()
    await cog.on_resumed()
    release.set()
    await first
    assert cog.service.run.await_count == 1
    assert not cog.needs_discovery


@pytest.mark.asyncio
async def test_sync_cog_does_not_start_tasks_before_discord_client_initialization():
    from discord.ext import commands

    from ridebot.cogs.ride_event_sync import RideEventSync

    bot = commands.Bot(command_prefix="!", intents=discord.Intents.none())
    cog = RideEventSync(bot)
    await cog.cog_load()
    assert not cog.reconcile.is_running()
    cog.cog_unload()
    await bot.close()


@pytest.mark.asyncio
async def test_legacy_non_discord_interface_updates_canonical_requests_atomically(
    store, monkeypatch
):
    from ridebot.repositories.non_discord_rides_repository import NonDiscordRidesRepository
    from shared.core.models import NonDiscordRides

    monkeypatch.setattr(
        module, "get_current_cycle_start", lambda: datetime(2026, 10, 19, tzinfo=UTC)
    )
    async with store() as session:
        legacy = await NonDiscordRidesRepository.create_ride(
            session,
            NonDiscordRides(name="Guest", date=date(2026, 10, 25), location="ERC", emoji="🍔"),
        )
    event = await RideEventsService.resolve_event(day="sunday")
    assert event is not None  # No Discord projection is required for a manual request.
    requests = (await RideEventsService.workflow(event.id))[1]
    assert [(r.name, r.return_preference) for r in requests] == [("Guest", "lunch")]
    async with store() as session:
        row = await NonDiscordRidesRepository.get_ride(session, legacy.name, legacy.date)
        await NonDiscordRidesRepository.delete_ride(session, row)
    assert (await RideEventsService.workflow(event.id))[1] == []
