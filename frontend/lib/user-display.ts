export interface UserDisplayInfo {
  name: string;
  initials: string;
}

/**
 * Derive a safe header display name and initials.
 * Never exposes the full email address as the primary username by default.
 */
export function getUserDisplayInfo(options: {
  displayName?: string | null;
  fullName?: string | null;
  email?: string | null;
}): UserDisplayInfo {
  const preferred = options.displayName?.trim() || options.fullName?.trim();
  if (preferred) {
    const parts = preferred.split(/\s+/).filter(Boolean);
    const initials =
      parts.length >= 2
        ? `${parts[0][0]}${parts[parts.length - 1][0]}`.toUpperCase()
        : preferred.slice(0, 2).toUpperCase();
    return { name: preferred, initials };
  }

  if (options.email) {
    const localPart = options.email.split("@")[0] ?? "";
    const cleaned = localPart
      .replace(/[._-]+/g, " ")
      .replace(/\d+/g, "")
      .trim();
    if (cleaned) {
      const words = cleaned.split(/\s+/).filter(Boolean);
      const title = words
        .map((w) => w.charAt(0).toUpperCase() + w.slice(1).toLowerCase())
        .join(" ");
      const initials =
        words.length >= 2
          ? `${words[0][0]}${words[words.length - 1][0]}`.toUpperCase()
          : title.slice(0, 2).toUpperCase();
      return { name: title, initials };
    }
  }

  return { name: "Researcher", initials: "RP" };
}
