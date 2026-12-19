/** Types for frontend/data/research/registry.json (built by backend/research/build_registry.py). */

export type Interval = [number, number, number]; // [point, low, high]
export type Num = number | "inf" | "-inf" | null;

export type TaskId = "gsm8k" | "mmlu" | "squad" | "mbpp";
export type TaskKey = TaskId | "pooled";

export interface TaskInfo {
  label: string;
  benchmark: string;
  profile: string;
  grading: string;
  output_cap: number;
}

export interface TaskResult {
  n: number;
  accuracy: number;
  energy_per_request_j: number;
  energy_per_correct_j: number;
  output_tokens_mean: number;
  input_tokens_mean: number;
  decode_tokens_per_s: number;
  latency_s_median: number;
}

export interface Coefficients {
  n_blocks: number;
  r2: number;
  idle_w: number;
  e0: Interval;
  c_p: Interval;
  c_d: Interval;
  c_x: Interval;
  cd_over_cp: number;
}

export interface ModelEntry {
  id: string;
  label: string;
  family: string;
  openrouter_id: string;
  total_params_b: number;
  active_params_b: number;
  moe: boolean;
  context_tokens: number;
  price_in_usd_per_m: number;
  price_out_usd_per_m: number;
  catalogue_score: number;
  measured_composite: number;
  speed_tokens_per_s: number;
  latency_s: number;
  coefficients: Coefficients;
  repeatability_icc: number;
  tasks: Record<TaskKey, TaskResult>;
}

export interface Hypothesis {
  id: string;
  claim: string;
  statistic: string;
  outcome: string;
  supported: boolean;
}

export interface PolicyRow {
  policy: string;
  evaluable: boolean;
  energy_J_per_item: number;
  saving_vs_large: number;
  saving_lo: number;
  saving_hi: number;
  accuracy: number;
  d_acc_pp: number;
  d_acc_lo: number;
  d_acc_hi: number;
  guard_pass: boolean;
}

export interface CascadeRow {
  task: TaskId;
  s1: string;
  s2: string;
  large: string;
  q_star_cal: number;
  q_cal: number;
  q_test: number;
  saving_J_test: number;
  saving_pct_test: number;
  predicted_saving: boolean;
  observed_saving: boolean;
  sign_correct: boolean;
  acc_cascade_test: number;
  acc_large_test: number;
  variant: string;
}

export interface Compressor {
  id: string;
  label: string;
  description: string;
  a_j: Interval;
  b_j_per_token: Interval;
  ratio_removed: number;
  accept_rate: number;
  seconds_per_call: number;
  l_star_llama3: Num;
  l_star_mistral: Num;
}

export interface ReferenceModel {
  id: string;
  label: string;
  n_blocks: number;
  r2: number;
  e0: Interval;
  c_p: Interval;
  c_d: Interval;
  c_x: Interval;
  cd_over_cp: number;
}

export interface E4Cell {
  model: string;
  workload: "A" | "B";
  level: number;
  condition: "I0" | "I1" | "I2" | "I3" | "I4" | "I5";
  n: number;
  changed_share: number;
  E0_mean: number;
  E_mean: number;
  C_mean: number;
  S_mean: number;
  S_lo: number;
  S_hi: number;
  S_pct_of_E0: number;
  T_in: number;
  dT_in: number;
  T_out: number;
  dT_out: number;
  rebound_R: number | null;
  acc: number;
  acc0: number;
  d_acc: number;
  d_acc_lo: number;
  d_acc_hi: number;
}

export interface OutputControlSummary {
  workload: string;
  energy_saving_pct: [number, number];
  output_token_change_pct: [number, number];
  accuracy_change_pp: [number, number];
}

export interface PredictorRow {
  model: string;
  spec: string;
  terms: string;
  n: number;
  k: number;
  r2: number;
  adj_r2: number;
  cv_r2: number;
}

export interface GcsPoint {
  model: string;
  gcs: number;
  t_in: number;
  t_out: number;
  energy_j: number;
}

export interface DatasetCard {
  id: string;
  group: "paper1" | "paper2" | "legacy";
  title: string;
  summary: string;
  rows: number;
  unit: string;
  collected: string;
  used_by: string[];
  limits: string;
  licence: string;
  legacy_note?: string;
  task_counts?: Record<string, number>;
  stats?: unknown;
  file: string | null;
  bytes?: number;
  sha256?: string;
}

export interface FigureEntry {
  paper: "paper1" | "paper2";
  src: string;
  title: string;
  caption: string;
}

export interface PaperSource {
  title: string;
  authors: string;
  status: string;
}

export interface Registry {
  meta: {
    generated: string;
    hardware: string;
    meter: string;
    energy_model: string;
    calibrated_range: { input_tokens: [number, number]; output_tokens: [number, number] };
    output_control_instructions: { reading: string; maths: string };
    sources: { paper1: PaperSource; paper2: PaperSource };
  };
  tasks: Record<TaskId, TaskInfo>;
  models: ModelEntry[];
  paper2: {
    summary: {
      items: number;
      models: number;
      split: { cal: number; test: number };
      policy_choices: Record<string, unknown>;
      mcdm_top1: Record<string, string>;
    };
    hypotheses: Hypothesis[];
    policies: PolicyRow[];
    cascade: CascadeRow[];
    mcdm: {
      equal_weight_ranks: { method: string; top1: string; ranks: Record<string, number> }[];
      method_tau: Record<string, Record<string, number>>;
      smaa: { method: string; model: string; b1: number; b_top3: number; expected_rank: number }[];
      weight_stability: { criterion: string; lo: number; hi: number }[];
    };
  };
  paper1: {
    hardware: string;
    reference_models: ReferenceModel[];
    compressors: Compressor[];
    interventions: Record<string, string>;
    e4_cells: E4Cell[];
    e4_breakeven: Record<string, Num | string>[];
    e4_prediction: { model: string; n_test_changed: number; r2_S: number; sign_agree: number; binom_p: number }[];
    output_control: Record<"A" | "B" | "B_zero_shot", OutputControlSummary>;
    predictors: PredictorRow[];
    gcs_scatter: GcsPoint[];
  };
  datasets: DatasetCard[];
  figures: FigureEntry[];
}
