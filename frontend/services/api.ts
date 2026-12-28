import type {
  DocumentRecord,
  DocumentUploadResponse,
  FollowUpMessage,
  ProfileResponse,
  ProgressEvent,
  ResearchMode,
  ResearchResponse,
  SessionDetailResponse,
  SessionSummary,
  UsageResponse,
} from "@/types/api";

const API_BASE =
  (process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000").replace(
    /\/+$/,
    ""
  ) + "/api/v1";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

async function apiFetch<T>(
  path: string,
  accessToken: string,
  init: RequestInit = {}
): Promise<T> {
  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${accessToken}`);
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!response.ok) {
    let detail = `Request failed (${response.status})`;
    try {
      const body = (await response.json()) as { detail?: string };
      if (body.detail) detail = body.detail;
    } catch {
      // Keep default sanitized message.
    }
    throw new ApiError(detail, response.status);
  }
  return (await response.json()) as T;
}

export const researchApi = {
  getProfile: (token: string) => apiFetch<ProfileResponse>("/profile", token),
  updateProfile: (token: string, displayName: string) =>
    apiFetch<ProfileResponse>("/profile", token, {
      method: "PATCH",
      body: JSON.stringify({ display_name: displayName }),
    }),
  getUsage: (token: string) => apiFetch<UsageResponse>("/usage", token),
  listSessions: (token: string) => apiFetch<SessionSummary[]>("/sessions", token),
  getSession: (token: string, sessionId: string) =>
    apiFetch<SessionDetailResponse>(`/sessions/${sessionId}`, token),
  deleteSession: (token: string, sessionId: string) =>
    apiFetch<{ deleted: boolean; session_id: string }>(
      `/sessions/${sessionId}`,
      token,
      { method: "DELETE" }
    ),
  listDocuments: (token: string) =>
    apiFetch<DocumentRecord[]>("/documents", token),
  uploadDocument: (token: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    return apiFetch<DocumentUploadResponse>("/documents/upload", token, {
      method: "POST",
      body: formData,
    });
  },
  deleteDocument: (token: string, documentId: string) =>
    apiFetch<{ deleted: boolean; document_id: string }>(
      `/documents/${documentId}`,
      token,
      { method: "DELETE" }
    ),
  askFollowUp: (token: string, sessionId: string, question: string) =>
    apiFetch<FollowUpMessage>(`/research/sessions/${sessionId}/follow-up`, token, {
      method: "POST",
      body: JSON.stringify({ question }),
    }),
  async downloadReportPdf(token: string, sessionId: string, fallbackTitle: string) {
    const response = await fetch(
      `${API_BASE}/research/sessions/${sessionId}/export-pdf`,
      {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      }
    );
    if (!response.ok) {
      throw new ApiError("Failed to export PDF report.", response.status);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${fallbackTitle.toLowerCase().replace(/[^a-z0-9]+/g, "-") || "research-report"}.pdf`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
  },
  async streamResearch(
    token: string,
    payload: { query: string; mode: ResearchMode; document_ids: string[] },
    handlers: {
      onProgress: (event: ProgressEvent) => void;
      onResult: (result: ResearchResponse) => void;
      onError: (message: string) => void;
    }
  ) {
    const response = await fetch(`${API_BASE}/research/stream`, {
      method: "POST",
      headers: {
        Authorization: `Bearer ${token}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify(payload),
    });

    if (!response.ok || !response.body) {
      let detail = `Research request failed (${response.status})`;
      try {
        const body = (await response.json()) as { detail?: string };
        if (body.detail) detail = body.detail;
      } catch {
        // ignore
      }
      handlers.onError(detail);
      return;
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += decoder.decode(value, { stream: true });
      const blocks = buffer.split("\n\n");
      buffer = blocks.pop() ?? "";

      for (const block of blocks) {
        let eventName = "message";
        let dataLine = "";
        for (const line of block.split("\n")) {
          if (line.startsWith("event: ")) eventName = line.slice(7).trim();
          if (line.startsWith("data: ")) dataLine += line.slice(6);
        }
        if (!dataLine) continue;
        const parsed = JSON.parse(dataLine) as unknown;
        if (eventName === "progress") {
          handlers.onProgress(parsed as ProgressEvent);
        } else if (eventName === "result") {
          handlers.onResult(parsed as ResearchResponse);
        } else if (eventName === "error") {
          const err = parsed as { detail?: string };
          handlers.onError(err.detail ?? "Research workflow encountered an error.");
        }
      }
    }
  },
};
