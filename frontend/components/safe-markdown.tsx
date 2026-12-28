"use client";

import { Fragment, useMemo } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

interface SafeMarkdownProps {
  content: string;
  validSourceIds?: Set<string>;
  onCitationClick?: (sourceId: string) => void;
}

const CITATION_SPLIT_RE = /(\[(?:[WD]\d+(?:\s*,\s*[WD]\d+)*)\])/g;
const ID_EXTRACT_RE = /\b([WD]\d+)\b/g;

function renderWithCitations(
  text: string,
  validSourceIds?: Set<string>,
  onCitationClick?: (sourceId: string) => void
) {
  const parts = text.split(CITATION_SPLIT_RE);
  return parts.map((part, idx) => {
    if (!part.startsWith("[") || !part.endsWith("]")) {
      return <Fragment key={idx}>{part}</Fragment>;
    }
    const ids = part.match(ID_EXTRACT_RE);
    if (!ids || ids.length === 0) {
      return <Fragment key={idx}>{part}</Fragment>;
    }
    return (
      <span key={idx} className="inline-flex items-center gap-0.5 align-baseline mx-0.5">
        {ids.map((id) => {
          const exists = !validSourceIds || validSourceIds.has(id);
          const isDoc = id.startsWith("D");
          const classes = isDoc
            ? "bg-emerald-50 text-emerald-700 border-emerald-200 hover:bg-emerald-100"
            : "bg-indigo-50 text-indigo-700 border-indigo-200 hover:bg-indigo-100";
          return (
            <button
              key={id}
              type="button"
              onClick={() => onCitationClick?.(id)}
              disabled={!exists || !onCitationClick}
              title={exists ? `Jump to source ${id}` : `Unlinked citation ${id}`}
              className={`rounded border px-1.5 py-0.5 font-mono text-[11px] font-medium leading-none transition-colors ${classes} disabled:opacity-50`}
            >
              {id}
            </button>
          );
        })}
      </span>
    );
  });
}

function transformChildren(
  children: React.ReactNode,
  validSourceIds?: Set<string>,
  onCitationClick?: (sourceId: string) => void
): React.ReactNode {
  if (typeof children === "string") {
    return renderWithCitations(children, validSourceIds, onCitationClick);
  }
  if (Array.isArray(children)) {
    return children.map((child, idx) => (
      <Fragment key={idx}>
        {typeof child === "string"
          ? renderWithCitations(child, validSourceIds, onCitationClick)
          : child}
      </Fragment>
    ));
  }
  return children;
}

export function SafeMarkdown({
  content,
  validSourceIds,
  onCitationClick,
}: SafeMarkdownProps) {
  const components = useMemo(
    () => ({
      p: ({ children }: { children?: React.ReactNode }) => (
        <p>{transformChildren(children, validSourceIds, onCitationClick)}</p>
      ),
      li: ({ children }: { children?: React.ReactNode }) => (
        <li>{transformChildren(children, validSourceIds, onCitationClick)}</li>
      ),
      a: ({
        href,
        children,
      }: {
        href?: string;
        children?: React.ReactNode;
      }) => {
        const safeHref =
          href && (href.startsWith("https://") || href.startsWith("http://"))
            ? href
            : "#";
        return (
          <a href={safeHref} target="_blank" rel="noopener noreferrer">
            {children}
          </a>
        );
      },
    }),
    [validSourceIds, onCitationClick]
  );

  return (
    <div className="rp-prose break-words">
      <ReactMarkdown remarkPlugins={[remarkGfm]} components={components}>
        {content}
      </ReactMarkdown>
    </div>
  );
}
