export interface Job {
  id: string;
  company: string;
  role: string;
  location: string;
  apply_url: string | null;
  age: string;
  /** ATS publish time when the source stored one. */
  posted_at?: string | null;
  source: string;
  ats_source: string;
  faang: boolean;
  no_sponsorship: boolean;
  citizenship_required: boolean;
  clearance_required?: boolean;
  advanced_degree: boolean;
  closed: boolean;
  applied: boolean;
  applied_at?: string | null;
  /** Calendar date to follow up, empty until the user picks one. */
  follow_up_on?: string | null;
  saved: boolean;
  saved_at?: string | null;
  flagged: boolean;
  flagged_at?: string | null;
  /** Minimum years required from JD when detected. */
  min_years_required?: number | null;
  sponsorship_available: boolean | null;
  sponsorship_match: string | null;
  sponsorship_confidence: number;
  /** Company has certified software H-1B filings in the loaded DOL fiscal year. */
  recent_sponsor?: boolean;
  recent_sponsor_filings?: number;
  recent_sponsor_name?: string | null;
  created_at: string;
  updated_at: string;
  /** Saved resume match score when listed with resumeId. */
  match_score?: number | null;
}

export interface JobStats {
  total: number;
  applied: number;
  remaining: number;
  saved: number;
  flagged: number;
  /** Visible roles that still have an empty description. */
  missing_description?: number;
  /** Share of visible roles with no description, rounded to a percent. */
  missing_description_pct?: number;
}

export interface JobListResponse {
  jobs: Job[];
  total: number;
  has_more: boolean;
  stats: JobStats;
}

export type AppliedFilter =
  | "queue"
  | "all"
  | "not_applied"
  | "applied"
  | "saved"
  | "flagged";

export interface JobSearchFilters {
  company: string;
  source: string;
  maxAge: string;
}
