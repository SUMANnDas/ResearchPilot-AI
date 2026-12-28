import Link from "next/link";
import { Compass } from "lucide-react";

interface BrandLogoProps {
  href?: string;
  compact?: boolean;
}

export function BrandLogo({ href = "/", compact = false }: BrandLogoProps) {
  const content = (
    <span className="inline-flex items-center gap-2.5">
      <span className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-indigo-700 text-white shadow-xs">
        <Compass className="h-4.5 w-4.5" aria-hidden="true" />
      </span>
      {!compact && (
        <span className="text-base font-semibold tracking-tight text-slate-900">
          ResearchPilot AI
        </span>
      )}
    </span>
  );

  if (!href) return content;
  return (
    <Link href={href} className="inline-flex items-center focus:outline-none">
      {content}
    </Link>
  );
}
