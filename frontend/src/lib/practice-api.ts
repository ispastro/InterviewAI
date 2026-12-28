import { apiClient } from './api-client';

/* ------------------------------------------------------------- AI keys */

export interface AIProvider {
  id: string;
  name: string;
  key_url: string | null;
  key_prefix: string | null;
  default_base_url: string | null;
  custom_base_url: boolean;
  suggested_models: string[];
}

export interface ModelInfo {
  id: string;
  name?: string | null;
  context_window?: number | null;
}

export type CredentialStatus = 'active' | 'invalid_key' | 'no_credit' | 'model_unavailable' | 'needs_reentry';

export interface Credential {
  id: string;
  provider: string;
  base_url: string;
  model: string;
  analysis_model: string | null;
  key_hint: string;
  is_default: boolean;
  status: CredentialStatus;
  last_error: string | null;
  last_validated_at: string | null;
  created_at: string;
}

// Plan creation uses the default credential when no explicit key is supplied.
export function hasActiveDefault(keys: Credential[]) {
  return keys.some(key => key.is_default && key.status === 'active');
}

export interface ModelDiscovery {
  models: ModelInfo[];
  listing_available: boolean;
  suggested_model: string | null;
}

export const keysApi = {
  providers: () => apiClient.get<AIProvider[]>('/api/ai-providers'),
  list: () => apiClient.get<Credential[]>('/api/me/ai-credentials'),
  discoverModels: (provider: string, apiKey: string, baseUrl?: string) =>
    apiClient.post<ModelDiscovery>(`/api/ai-providers/${provider}/models`, {
      api_key: apiKey,
      base_url: baseUrl || null,
    }),
  save: (body: { provider: string; api_key: string; base_url?: string | null; model: string; make_default: boolean }) =>
    apiClient.post<{ credential: Credential; available_models: ModelInfo[] }>('/api/me/ai-credentials', body),
  update: (id: string, body: { model?: string; is_default?: true }) =>
    apiClient.patch<Credential>(`/api/me/ai-credentials/${id}`, body),
  check: (id: string) =>
    apiClient.post<{ ok: boolean; status: CredentialStatus; message: string | null }>(`/api/me/ai-credentials/${id}/check`),
  remove: (id: string) => apiClient.delete<void>(`/api/me/ai-credentials/${id}`),
};

export const KEY_STATUS: Record<CredentialStatus, { label: string; tone: 'ok' | 'warn' | 'bad' }> = {
  active: { label: 'Working', tone: 'ok' },
  invalid_key: { label: 'Key rejected', tone: 'bad' },
  no_credit: { label: 'Out of credit', tone: 'warn' },
  model_unavailable: { label: 'Model unavailable', tone: 'warn' },
  needs_reentry: { label: 'Re-enter key', tone: 'bad' },
};

/* ------------------------------------------------------- practice plans */

export interface RubricLevel {
  score: number;
  label: string;
  indicator: string;
}

export interface Competency {
  id: string;
  name: string;
  source: 'requirement' | 'culture_value';
  source_text: string;
  description: string;
  weight: number;
  rubric: RubricLevel[];
}

export interface PlanQuestion {
  id: string;
  competency_id: string;
  kind: 'behavioral' | 'technical' | 'situational' | 'motivation';
  text: string;
  purpose: string;
  follow_ups: string[];
}

export interface PlanSummary {
  id: string;
  role_title: string;
  company: string | null;
  seniority: string | null;
  duration_minutes: number;
  version: number;
  created_at: string;
  updated_at: string;
}

export interface Plan extends PlanSummary {
  competencies: Competency[];
  questions: PlanQuestion[];
  notes: string | null;
  requirements: string[];
  culture_values: string[];
  job_description: string;
  cv_text: string | null;
  provider: string;
  model: string;
  input_tokens: number;
  output_tokens: number;
}

export const plansApi = {
  list: () => apiClient.get<PlanSummary[]>('/api/me/practice-plans'),
  get: (id: string) => apiClient.get<Plan>(`/api/me/practice-plans/${id}`),
  create: (body: { job_description: string; cv_text?: string | null; duration_minutes: number }) =>
    apiClient.post<Plan>('/api/me/practice-plans', body),
  regenerate: (id: string) => apiClient.post<Plan>(`/api/me/practice-plans/${id}/regenerate`, {}),
  remove: (id: string) => apiClient.delete<void>(`/api/me/practice-plans/${id}`),
  extractText: (file: File) =>
    apiClient.uploadFile<{ text: string; filename: string; characters: number }>('/api/documents/extract-text', file),
};

export const MIN_JOB_POST = 200;

/** "Backend Engineer · Stripe" */
export function planTitle(plan: Pick<PlanSummary, 'role_title' | 'company'>): string {
  return plan.company ? `${plan.role_title} · ${plan.company}` : plan.role_title;
}

export function relativeDate(iso: string): string {
  const days = Math.floor((Date.now() - new Date(iso).getTime()) / 86_400_000);
  if (days <= 0) return 'Today';
  if (days === 1) return 'Yesterday';
  if (days < 7) return `${days} days ago`;
  return new Date(iso).toLocaleDateString(undefined, { day: 'numeric', month: 'short' });
}

/* -------------------------------------------------- practice interviews */

export type InterviewStatus = 'in_progress' | 'finished' | 'scored';
export type TurnKind = 'main' | 'follow_up' | 'clarify' | 'closing';

export interface InterviewTurn {
  seq: number;
  kind: TurnKind;
  question_id: string | null;
  ai_text: string;
  answer: string | null;
  answer_source: 'typed' | 'voice' | null;
  asked_at: string;
  answered_at: string | null;
}

export interface SkillFeedback {
  id: string;
  name: string;
  weight: number;
  level: number | null;
  level_label: string | null;
  quotes: string[];
  went_well: string;
  to_improve: string;
}

export interface InterviewFeedback {
  summary: string;
  skills: SkillFeedback[];
  strengths: string[];
  next_steps: string[];
}

export interface InterviewSummary {
  id: string;
  plan_id: string | null;
  role_title: string;
  company: string | null;
  duration_minutes: number;
  status: InterviewStatus;
  ended_reason: 'completed' | 'time_up' | 'ended_early' | null;
  overall_score: number | null;
  created_at: string;
  finished_at: string | null;
}

export interface Interview extends InterviewSummary {
  question_index: number;
  question_count: number;
  elapsed_seconds: number;
  turns: InterviewTurn[];
  feedback: InterviewFeedback | null;
  provider: string | null;
  model: string | null;
  input_tokens: number;
  output_tokens: number;
}

const INTERVIEWS = '/api/me/practice-interviews';

export const interviewsApi = {
  recent: () => apiClient.get<InterviewSummary[]>(`${INTERVIEWS}?limit=5`),
  list: (planId?: string) =>
    apiClient.get<InterviewSummary[]>(planId ? `${INTERVIEWS}?plan_id=${encodeURIComponent(planId)}` : INTERVIEWS),
  get: (id: string) => apiClient.get<Interview>(`${INTERVIEWS}/${id}`),
  start: (planId: string) => apiClient.post<Interview>(INTERVIEWS, { plan_id: planId }),
  answer: (id: string, text: string, source: 'typed' | 'voice' = 'typed') =>
    apiClient.post<Interview>(`${INTERVIEWS}/${id}/answers`, { text, source }),
  end: (id: string) => apiClient.post<Interview>(`${INTERVIEWS}/${id}/end`),
  feedback: (id: string) => apiClient.post<Interview>(`${INTERVIEWS}/${id}/feedback`),
  remove: (id: string) => apiClient.delete<void>(`${INTERVIEWS}/${id}`),
};

/** Average skill level 1–4 as a short label. */
export function scoreLabel(score: number | null): string {
  if (score === null) return 'Not enough evidence';
  if (score >= 3.5) return 'Strong';
  if (score >= 2.5) return 'Solid';
  if (score >= 1.5) return 'Developing';
  return 'Early';
}
