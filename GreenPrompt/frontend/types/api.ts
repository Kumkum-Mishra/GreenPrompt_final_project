/** Response types of the backend /v2 API (backend/research). */
import type { Coefficients } from "./research";

export type LeverStatus = "recommended" | "safe" | "consider" | "not_worth" | "avoid";
export type Profile = "maths" | "knowledge" | "reading" | "code" | "open" | "image";

export interface Lever {
  id: "output_control" | "compression" | "neural_rewrite" | "trim";
  title: string;
  status: LeverStatus;
  saving_j: number | null;
  saving_pct: number | null;
  action: string;
  detail: string;
  accuracy_risk: string;
  evidence: string;
  new_output_tokens?: number;
  break_even_tokens?: number | "inf";
  break_even_tokens_no_rebound?: number | "inf";
}

export interface RecommendedModel {
  id: string;
  label: string;
  family: string;
  moe: boolean;
  accuracy: number;
  energy_per_request_j: number;
  energy_per_correct_j: number;
  output_tokens_mean: number;
}

export interface AnalyzeResponse {
  prompt_tokens: number;
  task: {
    profile: Profile;
    label: string;
    benchmark: string | null;
    confidence: string;
    scores: Record<Profile, number>;
    signals: string[];
    length_hint: string | null;
    requested_output_tokens: number | null;
  };
  trim: {
    original: string;
    trimmed: string;
    changed: boolean;
    removed: string[];
    rejected: string[];
    guard_passed: boolean;
    tokens: number;
  };
  recommendation: { recommended: RecommendedModel; reason: string; rule: string; task: string | null };
  notes: string[];
  message?: string;
  model: { id: string; label: string; moe: boolean; active_params_b: number; coefficients: Coefficients } | null;
  expected_output_tokens?: number;
  expected_output_source?: string;
  estimate: {
    total_j: number;
    low_j: number;
    high_j: number;
    fixed_j: number;
    input_j: number;
    output_j: number;
    interaction_j: number;
    in_calibrated_range: boolean;
    wh: number;
    grams_co2e: number;
    grid_g_per_kwh: number;
    accuracy: number | null;
    energy_per_correct_j: number | null;
    output_share: number | null;
    input_share: number | null;
  } | null;
  levers: Lever[];
  switch?: {
    to: string;
    to_label: string;
    energy_per_correct_change_pct: number;
    accuracy_change_pp: number;
  } | null;
}

export interface AnalyzeRequest {
  prompt: string;
  model?: string | null;
  expected_output_tokens?: number | null;
  task?: Profile | null;
  grid_g_per_kwh?: number;
}
