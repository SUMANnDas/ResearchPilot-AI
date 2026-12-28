"use client";

import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
} from "react";
import type { Session, User } from "@supabase/supabase-js";
import { createClient, isSupabaseConfigured } from "@/lib/supabase/client";
import { getUserDisplayInfo, type UserDisplayInfo } from "@/lib/user-display";
import { researchApi } from "@/services/api";

interface AuthContextValue {
  user: User | null;
  session: Session | null;
  accessToken: string | null;
  displayInfo: UserDisplayInfo;
  profileDisplayName: string | null;
  loading: boolean;
  configured: boolean;
  refreshProfile: () => Promise<void>;
  signOut: () => Promise<void>;
}

const AuthContext = createContext<AuthContextValue | null>(null);

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const configured = isSupabaseConfigured();
  const [session, setSession] = useState<Session | null>(null);
  const [profileDisplayName, setProfileDisplayName] = useState<string | null>(
    null
  );
  const [loading, setLoading] = useState(configured);

  const loadProfileName = useCallback(async (token: string | null) => {
    if (!token) {
      setProfileDisplayName(null);
      return;
    }
    try {
      const profile = await researchApi.getProfile(token);
      setProfileDisplayName(profile.display_name);
    } catch {
      // Fallback to Supabase user metadata if backend is temporarily unreachable.
    }
  }, []);

  useEffect(() => {
    if (!configured) return;

    const supabase = createClient();
    let mounted = true;

    supabase.auth.getSession().then(({ data }) => {
      if (!mounted) return;
      setSession(data.session);
      setLoading(false);
      if (data.session?.access_token) {
        void loadProfileName(data.session.access_token);
      }
    });

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, nextSession) => {
      if (!mounted) return;
      setSession(nextSession);
      setLoading(false);
      void loadProfileName(nextSession?.access_token ?? null);
    });

    return () => {
      mounted = false;
      subscription.unsubscribe();
    };
  }, [configured, loadProfileName]);

  const user = session?.user ?? null;
  const accessToken = session?.access_token ?? null;

  const displayInfo = useMemo(() => {
    const metadata = (user?.user_metadata ?? {}) as Record<string, unknown>;
    const fullName =
      typeof metadata.full_name === "string"
        ? metadata.full_name
        : typeof metadata.name === "string"
          ? metadata.name
          : null;
    return getUserDisplayInfo({
      displayName: profileDisplayName,
      fullName,
      email: user?.email ?? null,
    });
  }, [profileDisplayName, user]);

  const refreshProfile = useCallback(async () => {
    await loadProfileName(accessToken);
  }, [accessToken, loadProfileName]);

  const signOut = useCallback(async () => {
    if (!configured) return;
    const supabase = createClient();
    await supabase.auth.signOut();
    setSession(null);
    setProfileDisplayName(null);
  }, [configured]);

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      session,
      accessToken,
      displayInfo,
      profileDisplayName,
      loading,
      configured,
      refreshProfile,
      signOut,
    }),
    [
      user,
      session,
      accessToken,
      displayInfo,
      profileDisplayName,
      loading,
      configured,
      refreshProfile,
      signOut,
    ]
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error("useAuth must be used inside <AuthProvider>.");
  }
  return ctx;
}
