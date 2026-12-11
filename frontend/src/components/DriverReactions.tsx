import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Car } from 'lucide-react'
import { getAutomaticDay } from '../lib/utils'
import { apiFetch } from '../lib/api'
import { InfoToggleButton, InfoPanel } from './InfoHelp'
import { SegmentedControl } from './ui/segmented-control'
import ErrorMessage from "./ErrorMessage"
import { ListSkeleton } from './LoadingSkeleton'
import { QUERY_STALE_1_MIN, REACTION_REFETCH_INTERVAL_MS } from '../lib/constants'

import { CopyPill } from './CopyPill'
import { RefreshIconButton, SectionCard } from './shared'
import RideEventFreshness from './RideEventFreshness'
import type { RideFreshness } from '../types'

interface DriverReactionsData {
    freshness?: RideFreshness | null
    day: string
    reactions: Record<string, string[]>
    username_to_name: Record<string, string>
    message_found: boolean
}

function DriverReactions() {
    const [activeDay, setActiveDay] = useState<'friday' | 'sunday'>('friday')

    const [showInfo, setShowInfo] = useState(false)

    const capitalize = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)

    const {
        data,
        isLoading: loading,
        error,
        refetch
    } = useQuery<DriverReactionsData>({
        queryKey: ['driverReactions', activeDay],
        queryFn: async () => {
            const response = await apiFetch(`/api/check-pickups/driver-reactions/${activeDay}`)
            return response.json()
        },
        staleTime: QUERY_STALE_1_MIN,
        refetchInterval: REACTION_REFETCH_INTERVAL_MS,
    })

    const errorMessage = error instanceof Error ? error.message : error ? 'Unknown error' : ''

    const handleDayToggle = (day: 'friday' | 'sunday') => {
        setActiveDay(day)
    }

    const updateDayAndFetch = () => {
        const automaticDay = getAutomaticDay()
        if (automaticDay === activeDay) {
            refetch()
        } else {
            setActiveDay(automaticDay)
        }
    }

    return (
        <SectionCard
            icon={<Car className="h-4 w-4" />}
            title={`Driver Reactions (${capitalize(activeDay)})`}
            actions={
                <>
                    <RefreshIconButton onClick={updateDayAndFetch} isLoading={loading} />
                    <InfoToggleButton
                        isOpen={showInfo}
                        onClick={() => setShowInfo(!showInfo)}
                        title="About Driver Reactions"
                    />
                </>
            }
        >
                <RideEventFreshness freshness={data?.freshness} />
                <InfoPanel
                    isOpen={showInfo}
                    onClose={() => setShowInfo(false)}
                    title="About Driver Reactions"
                >
                    <div className="mb-3 p-3 bg-muted/50 rounded-lg border border-border">
                        <p className="text-sm font-medium text-foreground">
                            Currently viewing: <strong>{capitalize(activeDay)}</strong>
                        </p>
                        <p className="text-xs text-muted-foreground mt-1">
                            Automatically switches based on current time. Click refresh to reset.
                        </p>
                    </div>
                    <p className="mb-2">
                        This widget tracks emoji reactions from drivers in the driver chat channel.
                    </p>
                    <ul className="list-disc list-inside space-y-1 text-sm text-muted-foreground">
                        <li>Automatically switches between <strong>Friday</strong> and <strong>Sunday</strong> based on the current time.</li>
                        <li>Use the day toggle buttons to manually switch between Friday and Sunday views.</li>
                        <li>Click the refresh button to return to automatic mode and update data.</li>
                        <li>Expand the dropdown to see who reacted with each emoji.</li>
                        <li>Click on any driver's username to copy it to your clipboard.</li>
                    </ul>
                </InfoPanel>

                <div className="mb-4">
                    <SegmentedControl
                        options={[
                            { value: 'friday', label: 'Friday' },
                            { value: 'sunday', label: 'Sunday' },
                        ]}
                        value={activeDay}
                        onChange={handleDayToggle}
                        disabled={loading}
                    />
                </div>

                {loading && <ListSkeleton rows={4} />}

                {errorMessage && <ErrorMessage message={errorMessage} />}

                {!loading && !error && data && (
                    <>
                        {!data.message_found ? (
                            <div className="text-center py-4 text-muted-foreground italic">
                                No driver message found for {capitalize(activeDay)}.
                            </div>
                        ) : (
                            <div className="space-y-4">
                                {Object.keys(data.reactions).length === 0 ? (
                                    <div className="text-center py-4 text-muted-foreground">No reactions found yet.</div>
                                ) : (
                                    <details className="group border border-border rounded-lg bg-card overflow-hidden">
                                        <summary className="flex items-center justify-between p-4 cursor-pointer hover:bg-muted/50 transition-colors select-none list-none [&::-webkit-details-marker]:hidden">
                                            <span className="sr-only">Show driver reaction details</span>
                                            <div className="flex flex-wrap items-center gap-x-6 gap-y-2">
                                                {Object.entries(data.reactions).map(([emoji, usernames]) => (
                                                    <div key={emoji} className="flex items-center gap-2">
                                                        <span className="text-xl">{emoji}</span>
                                                        <span className="text-sm font-medium text-foreground">
                                                            {usernames.length}
                                                        </span>
                                                    </div>
                                                ))}
                                            </div>
                                            <span className="text-muted-foreground group-open:rotate-180 transition-transform duration-200 ml-4">
                                                ▼
                                            </span>
                                        </summary>
                                        <div className="px-4 pb-4 pt-0 border-t border-border">
                                            <div className="space-y-4 mt-4">
                                                {Object.entries(data.reactions).map(([emoji, usernames]) => (
                                                    <div key={emoji}>
                                                        <div className="flex items-center gap-2 mb-2">
                                                            <span className="text-lg">{emoji}</span>
                                                            <span className="text-sm font-medium text-muted-foreground uppercase tracking-widest text-xs">
                                                                {usernames.length} {usernames.length === 1 ? 'Driver' : 'Drivers'}
                                                            </span>
                                                        </div>
                                                        <div className="flex flex-wrap gap-2">
                                                            {usernames.map((username) => {
                                                                const displayName = data.username_to_name[username] || ("@" + username)
                                                                return (
                                                                    <CopyPill
                                                                        key={username}
                                                                        copyStr={"@" + username}
                                                                        displayStr={displayName}
                                                                    />
                                                                )
                                                            })}
                                                        </div>
                                                    </div>
                                                ))}
                                            </div>
                                        </div>
                                    </details>
                                )}
                            </div>
                        )}
                    </>
                )}
        </SectionCard>
    )
}

export default DriverReactions
