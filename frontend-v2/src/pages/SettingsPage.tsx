import { useEffect, useState } from 'react'
import { CheckCircle2, Loader2, Save } from 'lucide-react'
import AppShell from '../components/AppShell'
import { IntegrationBrandIcon } from '../components/BrandIcons'
import { useAuth } from '../contexts/AuthContext'
import { changePassword, getBrydges, updateUserProfile } from '../lib/api'
import type { Brydge } from '../types/index'

export default function SettingsPage() {
  const { user, supabaseConnected } = useAuth()
  const [brydges, setBrydges] = useState<Brydge[]>([])
  const [fullName, setFullName] = useState(user?.full_name || '')
  const [email, setEmail] = useState(user?.email || '')
  const [savingProfile, setSavingProfile] = useState(false)
  const [profileMessage, setProfileMessage] = useState<string | null>(null)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [savingPassword, setSavingPassword] = useState(false)
  const [passwordMessage, setPasswordMessage] = useState<string | null>(null)

  useEffect(() => {
    document.title = 'Settings — FLOW'
    if (user) {
      setFullName(user.full_name || '')
      setEmail(user.email || '')
    }
    getBrydges()
      .then((data) => setBrydges(Array.isArray(data) ? data : []))
      .catch(() => {})
  }, [user])

  const handleProfileSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setSavingProfile(true)
    setProfileMessage(null)
    try {
      await updateUserProfile({ full_name: fullName, email })
      setProfileMessage('Profile updated successfully.')
    } catch (err) {
      setProfileMessage(err instanceof Error ? err.message : 'Failed to update profile.')
    } finally {
      setSavingProfile(false)
    }
  }

  const handlePasswordSave = async (e: React.FormEvent) => {
    e.preventDefault()
    setPasswordMessage(null)
    if (newPassword !== confirmPassword) {
      setPasswordMessage('New passwords do not match.')
      return
    }
    setSavingPassword(true)
    try {
      await changePassword({
        current_password: currentPassword,
        new_password: newPassword,
      })
      setCurrentPassword('')
      setNewPassword('')
      setConfirmPassword('')
      setPasswordMessage('Password updated successfully.')
    } catch (err) {
      setPasswordMessage(err instanceof Error ? err.message : 'Failed to change password.')
    } finally {
      setSavingPassword(false)
    }
  }

  return (
    <AppShell
      title="Settings"
      subtitle="Account profile, security, and Supabase workspace status"
    >
      <div className="grid lg:grid-cols-12 gap-6">
        <div className="lg:col-span-7 space-y-6">
          {/* Profile */}
          <form
            onSubmit={handleProfileSave}
            className="rounded-2xl border border-foreground/10 bg-card p-6 space-y-5"
          >
            <div>
              <h2 className="text-base font-semibold">Profile</h2>
              <p className="text-xs text-muted-foreground mt-0.5">
                Update your FLOW workspace identity
              </p>
            </div>

            {profileMessage && (
              <div className="rounded-xl bg-secondary border border-foreground/10 px-4 py-2.5 text-xs">
                {profileMessage}
              </div>
            )}

            <div className="space-y-4">
              <div>
                <label className="block font-mono text-xs uppercase tracking-wider text-muted-foreground mb-1.5">
                  Full Name
                </label>
                <input
                  type="text"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className="w-full rounded-xl border border-foreground/15 bg-background px-4 py-2.5 text-sm focus:outline-none focus:border-foreground"
                />
              </div>
              <div>
                <label className="block font-mono text-xs uppercase tracking-wider text-muted-foreground mb-1.5">
                  Email
                </label>
                <input
                  type="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  className="w-full rounded-xl border border-foreground/15 bg-background px-4 py-2.5 text-sm focus:outline-none focus:border-foreground"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={savingProfile}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-foreground text-background hover:bg-foreground/90 text-xs font-medium cursor-pointer"
            >
              {savingProfile ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
              Save Profile
            </button>
          </form>

          {/* Password */}
          <form
            onSubmit={handlePasswordSave}
            className="rounded-2xl border border-foreground/10 bg-card p-6 space-y-5"
          >
            <div>
              <h2 className="text-base font-semibold">Security</h2>
              <p className="text-xs text-muted-foreground mt-0.5">
                Update your account password
              </p>
            </div>

            {passwordMessage && (
              <div className="rounded-xl bg-secondary border border-foreground/10 px-4 py-2.5 text-xs">
                {passwordMessage}
              </div>
            )}

            <div className="space-y-4">
              <div>
                <label className="block font-mono text-xs uppercase tracking-wider text-muted-foreground mb-1.5">
                  Current Password
                </label>
                <input
                  type="password"
                  required
                  value={currentPassword}
                  onChange={(e) => setCurrentPassword(e.target.value)}
                  className="w-full rounded-xl border border-foreground/15 bg-background px-4 py-2.5 text-sm focus:outline-none focus:border-foreground"
                />
              </div>
              <div>
                <label className="block font-mono text-xs uppercase tracking-wider text-muted-foreground mb-1.5">
                  New Password
                </label>
                <input
                  type="password"
                  required
                  value={newPassword}
                  onChange={(e) => setNewPassword(e.target.value)}
                  className="w-full rounded-xl border border-foreground/15 bg-background px-4 py-2.5 text-sm focus:outline-none focus:border-foreground"
                />
              </div>
              <div>
                <label className="block font-mono text-xs uppercase tracking-wider text-muted-foreground mb-1.5">
                  Confirm New Password
                </label>
                <input
                  type="password"
                  required
                  value={confirmPassword}
                  onChange={(e) => setConfirmPassword(e.target.value)}
                  className="w-full rounded-xl border border-foreground/15 bg-background px-4 py-2.5 text-sm focus:outline-none focus:border-foreground"
                />
              </div>
            </div>

            <button
              type="submit"
              disabled={savingPassword}
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-full bg-foreground text-background hover:bg-foreground/90 text-xs font-medium cursor-pointer"
            >
              {savingPassword ? <Loader2 className="w-3.5 h-3.5 animate-spin" /> : <Save className="w-3.5 h-3.5" />}
              Update Password
            </button>
          </form>
        </div>

        {/* Right Column: Platform & Integrations Status */}
        <div className="lg:col-span-5 space-y-6">
          <div className="rounded-2xl border border-foreground/10 bg-card p-6 space-y-4">
            <h2 className="text-base font-semibold">Supabase Connection</h2>
            <div className="rounded-xl bg-secondary/70 border border-foreground/10 p-4 flex items-center justify-between">
              <div>
                <div className="text-sm font-medium">
                  {supabaseConnected ? 'Connected' : 'Ready to Configure'}
                </div>
                <div className="font-mono text-[11px] text-muted-foreground mt-0.5">
                  {supabaseConnected
                    ? 'Auth, Realtime & PostgreSQL active'
                    : 'Set VITE_SUPABASE_URL & VITE_SUPABASE_ANON_KEY'}
                </div>
              </div>
              <CheckCircle2
                className={`w-5 h-5 ${
                  supabaseConnected ? 'text-emerald-600' : 'text-muted-foreground'
                }`}
              />
            </div>
          </div>

          <div className="rounded-2xl border border-foreground/10 bg-card p-6 space-y-4">
            <h2 className="text-base font-semibold">Connected Tools</h2>
            {brydges.filter((b) => b.is_active).length === 0 ? (
              <p className="text-xs text-muted-foreground">
                No active integrations connected yet.
              </p>
            ) : (
              <div className="space-y-2.5">
                {brydges
                  .filter((b) => b.is_active)
                  .map((b) => (
                    <div
                      key={b.id}
                      className="rounded-xl border border-foreground/10 bg-background/60 px-4 py-3 flex items-center justify-between"
                    >
                      <div className="flex items-center gap-2.5">
                        <IntegrationBrandIcon provider={b.brydge_type} className="w-4 h-4" />
                        <span className="text-sm font-medium capitalize">{b.brydge_type}</span>
                      </div>
                      <span className="font-mono text-xs text-muted-foreground capitalize">
                        {b.sync_status} ({b.sync_progress}%)
                      </span>
                    </div>
                  ))}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  )
}
