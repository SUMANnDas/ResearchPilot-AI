export type ResearchMode = "web" | "document" | "combined";
export type SourceKind = "web" | "document";

export interface SourceItem {
  id: string;
  kind: SourceKind;
  title: string;
  content: string;
  url: string | null;
  document_id: string | null;
  page_number: number | null;
  query: string | null;
  score: number | null;
  retrieved_at: string;
}

export interface ResearchPlan {
  objective: string;
  subtopics: string[];
  search_queries: string[];
  requires_web: boolean;
  requires_documents: boolean;
  expected_evidence: string[];
}

export interface ReportSection {
  heading: string;
  content: string;
}

export interface ResearchReport {
  title: string;
  executive_summary: string;
  sections: ReportSection[];
  limitations: string[];
  conflicting_evidence: string[];
  conclusion: string;
  follow_up_questions: string[];
  markdown: string;
}

export interface VerificationResult {
  is_sufficient: boolean;
  supported_claims: string[];
  unsupported_claims: string[];
  invalid_citations: string[];
  contradictions: string[];
  follow_up_queries: string[];
  summary: string;
}

export interface QualityMetrics {
  total_sources: number;
  web_sources: number;
  document_sources: number;
  cited_sources: number;
  citation_coverage_ratio: number;
  unsupported_claims_count: number;
  contradictions_count: number;
  retrieval_attempts: number;
  evidence_sufficient: boolean;
  note: string;
}

export interface ProgressEvent {
  node: string;
  status: string;
  message: string;
  timestamp: string;
  attempt: number;
}

export interface ResearchResponse {
  session_id: string;
  mode: ResearchMode;
  query: string;
  plan: ResearchPlan;
  report: ResearchReport;
  sources: SourceItem[];
  verification: VerificationResult;
  quality_metrics: QualityMetrics;
  progress_events: ProgressEvent[];
  retrieval_attempts: number;
}

export interface DocumentRecord {
  id: string;
  user_id: string;
  original_filename: string;
  mime_type: string | null;
  processing_status: "processing" | "ready" | "failed";
  error_message: string | null;
  file_size: number;
  page_count: number | null;
  chunk_count: number;
  embedding_model: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface DocumentUploadResponse {
  document: DocumentRecord;
  duplicate: boolean;
  message: string;
}

export interface ProfileResponse {
  id: string;
  display_name: string | null;
  avatar_url: string | null;
  email: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface UsageResponse {
  usage_date: string;
  research_requests: number;
  research_limit: number;
  remaining_requests: number;
  embedding_usage: number;
  max_upload_size_mb: number;
  max_documents_per_session: number;
}

export interface SessionSummary {
  id: string;
  title: string;
  research_mode: ResearchMode;
  status: "created" | "running" | "completed" | "failed";
  created_at: string | null;
  updated_at: string | null;
}

export interface FollowUpMessage {
  id: string;
  session_id: string;
  role: "user" | "assistant" | "system";
  content: string;
  created_at: string | null;
}

export interface SessionDetailResponse {
  session: SessionSummary;
  report: ResearchReport | null;
  sources: SourceItem[];
  quality_metrics: QualityMetrics | null;
  messages: FollowUpMessage[];
}
