/**
 * phone.ts
 *
 * JS mirror of `backend/ridebot/utils/phone.py` — keep in sync with it.
 * Validates/normalizes/formats US phone numbers for the Pickup Info admin UI.
 */

import { PhoneStatus } from '../../types'

// NANP: area code and exchange can't start with 0 or 1.
const PHONE_REGEX = /^(?:\+?1[\s.-]?)?\(?([2-9]\d{2})\)?[\s.-]?([2-9]\d{2})[\s.-]?(\d{4})$/

/**
 * Return the 10 bare digits if `raw` is a valid US number, else null (also
 * null for null/blank).
 */
export function normalizePhone(raw: string | null | undefined): string | null {
    if (raw == null) return null
    const trimmed = raw.trim()
    if (!trimmed) return null

    const match = PHONE_REGEX.exec(trimmed)
    if (!match) return null

    return `${match[1]}${match[2]}${match[3]}`
}

/**
 * Format valid numbers as `(858) 555-1234` and preserve invalid values
 * with surrounding whitespace removed. Return null for missing or blank values.
 */
export function formatPhone(stored: string | null | undefined): string | null {
    if (stored == null) return null
    const trimmed = stored.trim()
    if (!trimmed) return null

    const digits = normalizePhone(trimmed)
    if (digits !== null) {
        return `(${digits.slice(0, 3)}) ${digits.slice(3, 6)}-${digits.slice(6)}`
    }
    return trimmed
}

/** Classify a stored value using the same rules as the phone input. */
export function phoneStatus(stored: string | null | undefined): PhoneStatus {
    if (!stored?.trim()) {
        return PhoneStatus.Missing
    }
    if (normalizePhone(stored) === null) {
        return PhoneStatus.Invalid
    }
    return PhoneStatus.Ok
}

/** Client-side validity check for the form dialog — true for blank or a valid number. */
export function isValidPhoneInput(raw: string): boolean {
    const trimmed = raw.trim()
    if (!trimmed) return true
    return normalizePhone(trimmed) !== null
}
