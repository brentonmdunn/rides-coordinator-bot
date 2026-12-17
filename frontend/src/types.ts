/**
 * Represents a group of pickup locations logically tied together (e.g. by campus area).
 */
export interface HousingGroup {
    /** Emoji to represent the group visually */
    emoji: string
    /** Total number of people awaiting pickup in this group */
    count: number
    /** Dictionary mapping a specific location string to the list of people there */
    locations: {
        [location: string]: Array<{
            name: string
            discord_username: string | null
            drive_back: boolean
        }>
    }
}

/**
 * Response structure when fetching all pickup locations for a ride event.
 */
export interface RideFreshness {
    last_reconciled_at: string | null
    is_stale: boolean
    errors: string[]
    source_count: number
}

export interface LocationData {
    event_id?: number
    freshness?: RideFreshness | null
    /** Housing groups keyed by an identifier (e.g. "Scholars", "Off Campus") */
    housing_groups: {
        [groupName: string]: HousingGroup
    }
    /** List of discord usernames whose locations are unknown */
    unknown_users: string[]
}

/**
 * Represents a boolean configuration toggle downloaded from the backend.
 */
export interface FeatureFlag {
    id: number
    feature: string
    enabled: boolean
}

export interface AskRidesJobStatus {
    enabled: boolean
    will_send: boolean
    sent_this_week?: boolean
    reason: string | null
    next_run: string
    last_message?: {
        freshness?: RideFreshness | null
        message_id: string
        reactions: { [emoji: string]: number }
    } | null
    pause: PauseStatus
}

export interface PauseStatus {
    is_paused: boolean
    resume_after_date: string | null
    resume_send_date: string | null
}

export interface UpcomingDate {
    event_date: string
    send_date: string
    label: string
}

export interface AskRidesStatus {
    wednesday: AskRidesJobStatus
    friday: AskRidesJobStatus
    sunday: AskRidesJobStatus
    sunday_class: AskRidesJobStatus
}

export type FellowshipSeason = 'friday' | 'wednesday'

export interface GroupRidesResponse {
    event_id?: number | null
    freshness?: RideFreshness | null
    success: boolean
    summary: string | null
    groupings: string[] | null
    error: string | null
}

export interface RideCoverageUser {
    discord_username: string
    has_ride: boolean
}

export interface RideCoverage {
    freshness?: RideFreshness | null
    users: RideCoverageUser[]
    total: number
    assigned: number
    message_found: boolean
    has_coverage_entries: boolean
    is_in_visibility_window: boolean
}

// Raw shape of GET /api/map-locations (ungated read endpoint).
export interface MapLocation {
    name: string
    latitude: number
    longitude: number
    map_url: string
}

export interface MapLocationsResponse {
    locations: MapLocation[]
}

export interface PickupLocation {
    key: string
    value: string
}

// Client-side adapter shape derived from MapLocationsResponse (key === value === name);
// kept so RouteBuilder internals and useRouteGeometry stay unchanged.
export interface PickupLocationsResponse {
    locations: PickupLocation[]
    map_links: { [location: string]: string }
    coordinates: { [location: string]: { lat: number; lng: number } }
}

export interface MakeRouteResponse {
    success: boolean
    route: string | null
    error: string | null
}

export interface AskRidesReactionsData {
    needs_review?: number
    event_id?: number | null
    freshness?: RideFreshness | null
    message_type: string
    reactions: Record<string, string[]>
    username_to_name: Record<string, string>
    /** Names of non-Discord riders tagged with each emoji, for the day */
    non_discord?: Record<string, string[]>
    message_found: boolean
}

/**
 * Represents the access tier of the authenticated user.
 */
export type AccountRole = 'admin' | 'ride_coordinator' | 'viewer'

export interface UserPreferences {
    show_map_labels: boolean
}

/**
 * Identifiers for the four editable ask-rides Discord messages. Matches the
 * backend `AskRidesMessageType` StrEnum values.
 */
export type AskRidesMessageType =
    | 'wednesday_fellowship'
    | 'friday_fellowship'
    | 'sunday_service'
    | 'sunday_class'

/**
 * A title/body/color template — either the currently-effective (possibly
 * customized) version, or the pristine hardcoded default.
 */
export interface AskRidesMessageContent {
    title: string
    body: string
    color: string
    /** Reaction emojis the bot adds to the sent message. */
    reactions: string[]
}

/**
 * The effective template for one message type, as returned by
 * `GET /api/ask-rides/messages` and by the PUT/DELETE mutation responses.
 */
export interface AskRidesMessageTemplate extends AskRidesMessageContent {
    is_customized: boolean
    default: AskRidesMessageContent
}

/**
 * Response envelope for `GET /api/ask-rides/messages`.
 */
export interface AskRidesMessagesResponse {
    templates: Record<AskRidesMessageType, AskRidesMessageTemplate>
    allowed_colors: string[]
    allowed_placeholders: Record<AskRidesMessageType, string[]>
    max_reactions: number
}

/**
 * Response for `GET /api/ask-rides/coordinator` and the body/response shape
 * for `PUT /api/ask-rides/coordinator`.
 */
export interface AskRidesCoordinator {
    user_id: string | null
    configured: boolean
    username?: string
    /** Only present on GET when the bot could resolve the user. */
    display_name?: string
    warning?: string
}

/**
 * Identifiers for the two independently-schedulable ask-rides send slots.
 * Matches the backend `AskRidesScheduleSlot` StrEnum values.
 */
export type AskRidesScheduleSlot = 'wednesday_reminder' | 'fri_sun_group'

/**
 * The effective day/time for one schedule slot, as returned by
 * `GET /api/ask-rides/schedule` and by the PUT/DELETE mutation responses.
 * `day_of_week` is 0=Monday .. 6=Sunday.
 */
export interface AskRidesScheduleEntry {
    day_of_week: number
    hour: number
    minute: number
    is_customized: boolean
    /** Only present on the GET response — the days this slot may be set to. */
    allowed_days?: number[]
    warning?: string
}

/**
 * The daytime window (inclusive) that any slot's send time must fall within.
 */
export interface AskRidesScheduleTimeWindow {
    min_hour: number
    min_minute: number
    max_hour: number
    max_minute: number
}

/**
 * Response envelope for `GET /api/ask-rides/schedule`.
 */
export interface AskRidesScheduleResponse {
    schedules: Record<AskRidesScheduleSlot, AskRidesScheduleEntry>
    time_window: AskRidesScheduleTimeWindow
}

/**
 * A pickup location row from the management API (`GET /api/pickup-locations`).
 */
export interface ManagedPickupLocation {
    id: number
    name: string
    latitude: number
    longitude: number
    minutes_from_start: number | null
    minutes_to_end: number | null
    is_active: boolean
    is_seeded: boolean
}

/**
 * An undirected travel-time edge between two pickup locations.
 */
export interface PickupLocationEdge {
    id: number
    location_a_id: number
    location_b_id: number
    minutes: number
}

/**
 * Mapping from a campus living location to the pickup location used for it.
 */
export interface LivingLocationMapping {
    living_location: string
    pickup_location_id: number
}

/**
 * Response envelope for `GET /api/pickup-locations`.
 */
export interface ManagedPickupLocationsResponse {
    locations: ManagedPickupLocation[]
    edges: PickupLocationEdge[]
    living_mappings: LivingLocationMapping[]
    pickup_adjustment: number
    unreachable: string[]
}

/**
 * Full name of a day of the week, used by the late-reaction window settings.
 */
export type DayOfWeek = 'Monday' | 'Tuesday' | 'Wednesday' | 'Thursday' | 'Friday' | 'Saturday' | 'Sunday'

/**
 * A start/end day+time span defining when a rides reaction counts as "late".
 */
export interface LateReactionWindow {
    start_day: DayOfWeek
    start_time: string
    end_day: DayOfWeek
    end_time: string
}

/**
 * Response/request body shape for `GET`/`PUT /api/ask-rides/late-reaction-windows`.
 */
export interface LateReactionWindows {
    wednesday: LateReactionWindow
    friday: LateReactionWindow
    sunday: LateReactionWindow
}

export const PhoneStatus = {
    Ok: 'ok',
    Invalid: 'invalid',
    Missing: 'missing',
} as const

export type PhoneStatus = typeof PhoneStatus[keyof typeof PhoneStatus]

/**
 * A pickup info entry from `GET /api/pickup-info`.
 */
export interface PickupInfoPerson {
    id: number
    name: string
    discord_username: string | null
    /** Discord snowflake, kept as a string to avoid JS number precision loss. */
    discord_user_id: string | null
    year: string | null
    location: string | null
    /** Raw stored value — 10 bare digits when valid, or the as-typed value when invalid. */
    phone: string | null
    /** Formatted as `(858) 555-1234`, or null when there's nothing to show. */
    phone_display: string | null
    phone_status: PhoneStatus
    /** ISO 8601 timestamp. */
    updated_at: string | null
}

/**
 * Valid select values from `GET /api/pickup-info/options`.
 */
export interface PickupInfoOptions {
    years: string[]
    locations: string[]
}

/**
 * Request body for `POST /api/pickup-info` (and, partially, `PATCH /api/pickup-info/{id}`).
 */
export interface PickupInfoPersonInput {
    name: string
    discord_username: string | null
    year: string | null
    location: string | null
    phone?: string | null
}

/**
 * Identifiers for the two independently-schedulable pickup summary jobs.
 * Matches the backend `PickupSummarySlot` StrEnum values.
 */
export type PickupSummarySlot = 'friday' | 'sunday'

/**
 * The effective enabled/day/time for one pickup summary slot, as returned by
 * `GET /api/ask-rides/pickup-summaries` and by the PUT/DELETE mutation responses.
 * `day_of_week` is 0=Monday .. 6=Sunday.
 */
export interface PickupSummaryEntry {
    enabled: boolean
    day_of_week: number
    hour: number
    minute: number
    is_customized: boolean
    /** Only present on the GET response — the days this slot may be set to. */
    allowed_days?: number[]
    /** Only present on the GET response — the pristine hardcoded default. */
    default?: { day_of_week: number; hour: number; minute: number }
    warning?: string | null
}

/**
 * Response envelope for `GET /api/ask-rides/pickup-summaries`.
 */
export interface PickupSummariesResponse {
    summaries: Record<PickupSummarySlot, PickupSummaryEntry>
    time_window: AskRidesScheduleTimeWindow
}
