"use client";

import { Suspense, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { CheckCircle2, Loader2, Mail } from "lucide-react";
import { AuthCard } from "@/components/auth-card";
import { createClient, isSupabaseConfigured } from "@/lib/supabase/client";

function VerifyEmailContent() {
  const searchParams = useSearchParams();
  const email = searchParams.get("email") || "";
  const [sending, setSending] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function handleResend() {
    if (!email || !isSupabaseConfigured()) return;
    setSending(true);
    setError(null);
    setMessage(null);
    try {
      const supabase = createClient();
      const redirectBase =
        process.env.NEXT_PUBLIC_SITE_URL || window.location.origin;
      const { error: resendErr } = await supabase.auth.resend({
        type: "signup",
        email,
        options: { emailRedirectTo: `${redirectBase}/auth/callback?next=/dashboard` },
      });
      if (resendErr) setError(resendErr.message);
      else setMessage("Verification email sent. Check your inbox and spam folder.");
    } finally {
      setSending(false);
    }
  }

  return (
    <AuthCard
      title="Check your email"
      subtitle="We sent a verification link to confirm your account."
      footer={
        <Link
          href="/login"
          className="font-medium text-indigo-700 hover:text-indigo-800"
        >
          Back to sign in
        </Link>
      }
    >
      <div className="flex flex-col items-center text-center">
        <div className="flex h-12 w-12 items-center justify-center rounded-full bg-indigo-50 text-indigo-700">
          <Mail className="h-6 w-6" />
        </div>
        <p className="mt-4 text-sm leading-relaxed text-slate-600">
          Open the link we sent{email ? ` to ${email}` : ""} to verify your email
          address and automatically enter your dashboard.
        </p>

        {message && (
          <div className="mt-4 flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-700">
            <CheckCircle2 className="h-4 w-4 shrink-0" />
            <span>{message}</span>
          </div>
        )}
        {error && (
          <p className="mt-4 text-xs text-red-600">{error}</p>
        )}

        {email && (
          <button
            type="button"
            onClick={handleResend}
            disabled={sending}
            className="mt-6 inline-flex items-center gap-2 rounded-lg border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-60"
          >
            {sending && <Loader2 className="h-4 w-4 animate-spin" />}
            Resend verification email
          </button>
        )}
      </div>
    </AuthCard>
  );
}

export default function VerifyEmailPage() {
  return (
    <Suspense
      fallback={
        <div className="flex min-h-screen items-center justify-center bg-slate-50">
          <Loader2 className="h-5 w-5 animate-spin text-indigo-700" />
        </div>
      }
    >
      <VerifyEmailContent />
    </Suspense>
  );
}
