import { createClient, type RealtimeChannel, type SupabaseClient } from '@supabase/supabase-js'

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL as string | undefined
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY as string | undefined

export const isSupabaseConfigured = Boolean(supabaseUrl && supabaseAnonKey)

export const supabase: SupabaseClient | null = isSupabaseConfigured
  ? createClient(supabaseUrl!, supabaseAnonKey!, {
      auth: {
        persistSession: true,
        autoRefreshToken: true,
        detectSessionInUrl: true,
      },
      realtime: {
        params: {
          eventsPerSecond: 10,
        },
      },
    })
  : null

/**
 * Subscribe to Supabase Realtime Postgres changes on a table (e.g. 'brydges', 'agent_executions').
 * Returns an unsubscribe callback, or a no-op if Supabase is not configured.
 */
export function subscribeToTableChanges(
  table: string,
  onChange: () => void,
  channelName?: string
): () => void {
  if (!supabase) return () => {}

  const channel: RealtimeChannel = supabase
    .channel(channelName || `flow-${table}-changes`)
    .on(
      'postgres_changes',
      { event: '*', schema: 'public', table },
      () => {
        onChange()
      }
    )
    .subscribe()

  return () => {
    supabase.removeChannel(channel)
  }
}
