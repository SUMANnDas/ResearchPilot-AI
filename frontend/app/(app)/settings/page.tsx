"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, CheckCircle2, Loader2, LogOut } from "lucide-react";
import { useAuth } from "@/components/auth-provider";
import { researchApi } from "@/services/api";
import type { UsageResponse } from "@/types/api";

export default function SettingsPage() {
  const router = useRouter();
  const { user, accessToken, displayInfo, refreshProfile, signOut } = useAuth();

  const [draftName, setDraftName] = useState<string | null>(null);
  const displayName = draftName ?? displayInfo.name;
  const [usage, setUsage] = useState<UsageResponse | null>(null);
  const [saving, setSaving] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!accessToken) return;
    researchApi
      .getUsage(accessToken)
      .then(setUsage)
      .catch(() => {
        // Handled cleanly if backend is offline.
      });
  }, [accessToken]);

  async function handleSaveProfile(e: React.FormEvent) {
    e.preventDefault();
    if (!accessToken) return;
    const trimmed = displayName.trim();
    if (!trimmed) {
      setError("Display name cannot be blank.");
      return;
    }
    setSaving(true);
    setError(null);
    setMessage(null);
    try {
      await researchApi.updateProfile(accessToken, trimmed);
      await refreshProfile();
      setDraftName(null);
      setMessage("Display name updated.");
    } catch (err: unknown) {
      setError(
        err instanceof Error ? err.message : "Could not save profile changes."
      );
    } finally {
      setSaving(false);
    }
  }

  async function handleSignOut() {
    await signOut();
    router.replace("/login");
  }

  return (
    <div className="max-w-2xl space-y-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-slate-900">
          Account Settings
        </h1>
        <p className="mt-1 text-sm text-slate-600">
          Manage your profile display name and review your daily usage limits.
        </p>
      </div>

      {/* Profile */}
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-base font-semibold text-slate-900">Profile</h2>
        <p className="mt-1 text-xs text-slate-500">
          Your profile name is only used in your account header and never alters
          uploaded document metadata or research citations.
        </p>

        <form onSubmit={handleSaveProfile} className="mt-5 space-y-4">
          {error && (
            <div
              role="alert"
              className="flex items-start gap-2 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-sm text-red-700"
            >
              <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
              <span>{error}</span>
            </div>
          )}
          {message && (
            <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-sm text-emerald-700">
              <CheckCircle2 className="h-4 w-4 shrink-0" />
              <span>{message}</span>
            </div>
          )}

          <div>
            <label
              htmlFor="settings-name"
              className="block text-sm font-medium text-slate-700"
            >
              Preferred display name
            </label>
            <input
              id="settings-name"
              type="text"
              required
              maxLength={80}
              value={displayName}
              onChange={(e) => setDraftName(e.target.value)}
              className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm text-slate-900 focus:border-indigo-600 focus:outline-none focus:ring-2 focus:ring-indigo-100"
            />
          </div>

          <div>
            <p className="text-sm font-medium text-slate-700">Account email</p>
            <p className="mt-1 text-sm text-slate-500">{user?.email ?? "—"}</p>
          </div>

          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 rounded-lg bg-indigo-700 px-4 py-2 text-sm font-medium text-white hover:bg-indigo-800 disabled:opacity-60"
          >
            {saving && <Loader2 className="h-4 w-4 animate-spin" />}
            Save changes
          </button>
        </form>
      </section>

      {/* Usage & limits */}
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-base font-semibold text-slate-900">
          Usage &amp; limits
        </h2>
        {usage ? (
          <dl className="mt-4 grid gap-4 text-sm sm:grid-cols-2">
            <div className="rounded-lg bg-slate-50 p-3.5">
              <dt className="text-xs text-slate-500">Research runs today</dt>
              <dd className="mt-1 font-semibold text-slate-900">
                {usage.research_requests} / {usage.research_limit}
              </dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3.5">
              <dt className="text-xs text-slate-500">Direct upload limit</dt>
              <dd className="mt-1 font-semibold text-slate-900">
                {usage.max_upload_size_mb} MB per file
              </dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3.5">
              <dt className="text-xs text-slate-500">Documents per session</dt>
              <dd className="mt-1 font-semibold text-slate-900">
                Up to {usage.max_documents_per_session}
              </dd>
            </div>
            <div className="rounded-lg bg-slate-50 p-3.5">
              <dt className="text-xs text-slate-500">Tracking date</dt>
              <dd className="mt-1 font-semibold text-slate-900">
                {usage.usage_date}
              </dd>
            </div>
          </dl>
        ) : (
          <p className="mt-3 text-sm text-slate-500">
            Usage statistics appear once connected to the backend.
          </p>
        )}
      </section>

      {/* Sign out */}
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-base font-semibold text-slate-900">Session</h2>
        <p className="mt-1 text-sm text-slate-600">
          Sign out of your active ResearchPilot AI session on this browser.
        </p>
        <button
          type="button"
          onClick={handleSignOut}
          className="mt-4 inline-flex items-center gap-2 rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50"
        >
          <LogOut className="h-4 w-4" />
          Sign out
        </button>
      </section>
    </div>
  );
}
