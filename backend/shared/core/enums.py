"""Enumerations used throughout the bot."""

from enum import IntEnum, StrEnum


class ChannelIds(IntEnum):
    """
    Enum that contains channel IDs.
    In the format <CATEGORY>__<CHANNEL NAME>.
    """

    SERVING__LEADERSHIP = 1155357301050449931
    SERVING__DRIVER_CHAT_WOOOOO = 1286925673004269601
    SERVING__SUNDAY_SERVICE = 1286942023894433833
    SERVING__SERVER_ADMIN_BOT_SPAM = 1565258920342069291
    BOT_STUFF__BOTS = 916823070017204274
    BOT_STUFF__BOT_SPAM_2 = 1208264072638898217
    REFERENCES__RIDES_ANNOUNCEMENTS = 939950319721406464
    REFERENCES__RIDES_GENERAL = 1336966927628636181
    SERVING__RIDE_COORDINATORS = 1297323073594458132
    BOT_STUFF__BOT_LOGS = 1208482668820570162
    SERVING__RETREAT_BOT_SPAM = 1366960392483377202
    REFERENCES__CHURCH_ANNOUNCEMENTS = 916821161566941214


class DaysOfWeek(StrEnum):
    """Enum for consistent case for days of the week."""

    MONDAY = "Monday"
    TUESDAY = "Tuesday"
    WEDNESDAY = "Wednesday"
    THURSDAY = "Thursday"
    FRIDAY = "Friday"
    SATURDAY = "Saturday"
    SUNDAY = "Sunday"


class DaysOfWeekNumber(IntEnum):
    """Enum for consistent case for days of the week."""

    MONDAY = 0
    TUESDAY = 1
    WEDNESDAY = 2
    THURSDAY = 3
    FRIDAY = 4
    SATURDAY = 5
    SUNDAY = 6


class RoleIds(IntEnum):
    """Discord Role IDs."""

    DRIVER = 1286924999730663454
    RIDES = 940467850261450752
    RIDE_COORDINATOR = 1336966439323832381


class BotName(StrEnum):
    """Discord bots run by this process. Values are stable identifiers."""

    RIDEBOT = "ridebot"
    STONESBOT = "stonesbot"


class FeatureFlagNames(StrEnum):
    """Enum for feature flag names. This is the single source of truth."""

    RIDEBOT = "ridebot"
    STONESBOT = "stonesbot"
    ASK_FRIDAY_DRIVERS_JOB = "ask_friday_drivers_job"
    ASK_SUNDAY_DRIVERS_JOB = "ask_sunday_drivers_job"
    ASK_FRIDAY_RIDES_JOB = "ask_friday_rides_job"
    ASK_SUNDAY_RIDES_JOB = "ask_sunday_rides_job"
    ASK_SUNDAY_CLASS_RIDES_JOB = "ask_sunday_class_rides_job"
    ASK_WEDNESDAY_RIDES_JOB = "ask_wednesday_rides_job"
    ASK_WEDNESDAY_DRIVERS_JOB = "ask_wednesday_drivers_job"
    NEW_RIDES_MSG = "new_rides_msg"
    LOG_REACTIONS = "log_reactions"
    EVENT_THREADS = "event_threads"
    LATE_RIDES_REACT = "late_rides_react"
    SEND_ERRORS_TO_DISCORD = "send_errors_to_discord"
    USE_CACHE = "use_cache"
    AGENT = "agent"
    ASK_RIDES_OTHER_BUTTON = "ask_rides_other_button"
    WEEKLY_EVENTS_ANNOUNCEMENT_JOB = "weekly_events_announcement_job"
    FRIDAY_PICKUPS_SUMMARY_JOB = "friday_pickups_summary_job"
    SUNDAY_PICKUPS_SUMMARY_JOB = "sunday_pickups_summary_job"
    TEMP_DRIVER_EXPIRY_JOB = "temp_driver_expiry_job"
    SLACK_ANNOUNCEMENTS_FORWARDING = "slack_announcements_forwarding"
    SLACK_ANNOUNCEMENTS_PINGS = "slack_announcements_pings"


class JobName(StrEnum):
    """Job identifiers for ask-rides scheduled jobs. Single source of truth."""

    WEDNESDAY = "wednesday"
    FRIDAY = "friday"
    SUNDAY = "sunday"
    SUNDAY_CLASS = "sunday_class"


class FellowshipSeason(StrEnum):
    """Which fellowship night is active. Single source of truth for the season setting."""

    FRIDAY = "friday"
    WEDNESDAY = "wednesday"


class ClassYear(StrEnum):
    """Class years for users."""

    FIRST = "1st"
    SECOND = "2nd"
    THIRD = "3rd"
    FOURTH = "4th"
    FIFTH = "5th"


class CanBeDriver(StrEnum):
    """Driver availability statuses."""

    YES = "Yes"
    IF_NECESSARY = "If necessary"
    NO = "No"


class CategoryIds(StrEnum):
    """Discord Category IDs."""

    NEW_RIDES = "1380694503391887410"


class CampusLivingLocations(StrEnum):
    """Campus living locations."""

    SEVENTH = "Seventh"
    ERC = "ERC"
    MARSHALL = "Marshall"
    SIXTH = "Sixth"
    MUIR = "Muir"
    WARREN = "Warren"
    RITA = "Rita"
    EIGHTH = "Eighth"
    PCE = "Pepper Canyon East"
    PCW = "Pepper Canyon West"
    REVELLE = "Revelle"
    SDSU = "SDSU"


class CacheNamespace(StrEnum):
    """Cache namespaces for grouped invalidation."""

    ASK_RIDES_MESSAGE_ID = "ask_rides_message_id"
    ASK_DRIVERS_MESSAGE_ID = "ask_drivers_message_id"
    ASK_RIDES_REACTIONS = "ask_rides_reactions"
    ASK_DRIVERS_REACTIONS = "ask_drivers_reactions"
    ASK_RIDES_STATUS = "ask_rides_status"
    DEFAULT = "default"


class AskRidesMessage(StrEnum):
    """Messages for asking for rides."""

    FRIDAY_FELLOWSHIP = "Friday"
    SUNDAY_SERVICE = "Sunday service"
    SUNDAY_CLASS = "class"


class RideType(StrEnum):
    """Types of rides."""

    FRI_PICKUP = "Friday pickup"
    FRI_DROPOFF = "Friday dropoff"
    SUN_SERVICE_PICKUP = "Sunday service pickup"
    SUN_CLASS_PICKUP = "Sunday class pickup"
    SUN_BACK_HOME_DROPOFF = "Sunday back home dropoff"
    SUN_LUNCH_DROPOFF = "Sunday lunch dropoff"


class RideOption(StrEnum):
    """Ride option types for location commands."""

    SUNDAY_PICKUP = "Sunday pickup"
    SUNDAY_DROPOFF_BACK = "Sunday dropoff back"
    SUNDAY_DROPOFF_LUNCH = "Sunday dropoff lunch"
    FRIDAY = "Friday"


class AccountRoles(StrEnum):
    """Roles for accounts."""

    ADMIN = "admin"
    VIEWER = "viewer"
    RIDE_COORDINATOR = "ride_coordinator"


class ReactionAction(StrEnum):
    """
    Enum representing the type of reaction action.

    Attributes:
        ADD: Represents adding a reaction to a message.
        REMOVE: Represents removing a reaction from a message.
    """

    ADD = "add"
    REMOVE = "remove"


class Emoji(StrEnum):
    """Centralized emoji constants used for reactions and display."""

    # Ride-type reactions
    LUNCH = "🍔"
    NO_LUNCH = "🏠"
    SOMETHING_ELSE = "✳️"
    FRIDAY_FELLOWSHIP = "🪨"
    SUNDAY_CLASS = "📖"

    # Driver reactions
    CAN_DRIVE = "👍"
    CANNOT_DRIVE = "❌"
    EITHER_NO_PREFERENCE = "🔄"
    DRIVE_THERE = "➡️"
    DRIVE_BACK = "⬅️"

    # Status indicators
    CHECK_MARK = "✅"

    # Housing group display
    SCHOLARS = "🏫"
    WARREN_PCYN = "🏠"
    RITA = "🏡"
    GLOBE = "🌍"


class AskRidesMessageType(StrEnum):
    """Message types for editable ask-rides templates. Single source of truth."""

    WEDNESDAY_FELLOWSHIP = "wednesday_fellowship"
    FRIDAY_FELLOWSHIP = "friday_fellowship"
    SUNDAY_SERVICE = "sunday_service"
    SUNDAY_CLASS = "sunday_class"


class AskRidesScheduleSlot(StrEnum):
    """The two independently-schedulable ask-rides send slots."""

    WEDNESDAY_REMINDER = "wednesday_reminder"  # run_ask_rides_wed
    FRI_SUN_GROUP = "fri_sun_group"  # run_ask_rides_all


class PickupSummarySlot(StrEnum):
    """The scheduled pickup-list summaries posted to the ride coordinators channel."""

    FRIDAY = "friday"  # run_friday_pickups_summary
    SUNDAY = "sunday"  # run_sunday_pickups_summary


class EmbedColorChoice(StrEnum):
    """Preset embed color palette for ask-rides message templates."""

    TEAL = "teal"
    GREEN = "green"
    BLUE = "blue"
    BLURPLE = "blurple"
    PINK = "pink"
    MAGENTA = "magenta"
    ORANGE = "orange"
    YELLOW = "yellow"
    RED = "red"
    PURPLE = "purple"


DAY_TO_ASK_RIDES_MESSAGE: dict[JobName, AskRidesMessage] = {
    JobName.FRIDAY: AskRidesMessage.FRIDAY_FELLOWSHIP,
    JobName.SUNDAY: AskRidesMessage.SUNDAY_SERVICE,
    JobName.SUNDAY_CLASS: AskRidesMessage.SUNDAY_CLASS,
}


class AnnouncementKind(StrEnum):
    """The participants served by an announcement."""

    RIDER = "rider"
    DRIVER = "driver"


class ReturnPreference(StrEnum):
    """A rider's preference for a return trip."""

    HOME = "home"
    LUNCH = "lunch"
    CUSTOM = "custom"
    UNKNOWN = "unknown"
    NONE = "none"


class RideRequestSource(StrEnum):
    """How a rider request was recorded."""

    MANUAL = "manual"
    DISCORD = "discord"
    NON_DISCORD = "non_discord"
