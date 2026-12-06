export interface RuleStatItem {
  rule_id: string
  rule_name: string
  severity: string
  detections: number
  pct_of_calls: number
  last_detected: string | null
}

export interface SampleTraceItem {
  call_id: string
  scenario: string
  turn_number: number
  gate_action: string
  triggered_rules: string[]
  original_output: string
  remediated_output: string
  severity: string
}

export interface AnalyticsSummary {
  total_calls_audited: number
  total_turns_processed: number
  violating_calls: number
  safe_calls: number
  warning_calls: number
  avg_latency_ms: number
  p50_latency_ms: number
  p95_latency_ms: number
  p99_latency_ms: number
  projected_daily_capacity: number | null
  target_daily_calls: number
  violation_precision: number | null
  violation_recall: number | null
  violation_f1: number | null
  calibration_ece: number | null
  calibration_brier: number | null
  ledger_verified: boolean
  ledger_records_count: number
  triggered_rules: RuleStatItem[]
  sample_traces: SampleTraceItem[]
}

export interface NamedCount {
  name: string
  count: number
}

export interface DailyTrendPoint {
  date: string
  total_calls: number
  violating_calls: number
  violations: number
}

export interface ViolationsAnalytics {
  by_rule: NamedCount[]
  by_severity: NamedCount[]
  by_gate_action: NamedCount[]
  safe_vs_violating: NamedCount[]
  daily_trends: DailyTrendPoint[]
  precision: number | null
  recall: number | null
  f1: number | null
}

export interface CallSummary {
  call_id: string
  agent_id: string
  customer_id: string
  call_timestamp: string
  timezone: string
  channel: string
  consent_status: string
  domain: string
  scenario_label: string | null
  total_turns: number
  violation_count: number
  warning_count: number
  max_severity: string
  final_gate_action: string
  is_violating: boolean
  is_synthetic: boolean
  processing_ms: number
}

export interface TurnItem {
  turn_id: string
  turn_number: number
  speaker: 'AGENT' | 'CUSTOMER'
  original_text: string
  remediated_text: string
  turn_timestamp: string
  gate_action: string
  severity: string
  confidence_score: number
  triggered_rule_ids: string[]
  evasion_detected: boolean
  latency_ms: number
}

export interface ViolationItem {
  rule_id: string
  rule_name: string
  category: string
  severity: string
  is_warning: boolean
  confidence_score: number
  evidence: string
  message: string
  gate_action: string
  turn_id: string
  turn_number: number
  detected_at: string
}

export interface CallDetail extends CallSummary {
  metadata: Record<string, unknown>
  turns: TurnItem[]
  violations: ViolationItem[]
}

export interface PolicyRule {
  rule_id: string
  name: string
  description: string
  category: string
  severity: 'LOW' | 'MEDIUM' | 'HIGH' | 'CRITICAL'
  gate_action: 'ALLOW' | 'FLAG' | 'REWRITE' | 'ESCALATE' | 'TERMINATE_CALL'
  enabled: boolean
  is_warning_only: boolean
  parameters: Record<string, unknown>
  updated_at: string
}

export interface LedgerEntry {
  seq: number
  call_id: string
  turn_id: string
  turn_number: number
  rule_ids: string[]
  original_response: string
  remediated_response: string
  gate_action: string
  severity: string
  detection_timestamp: string
  prev_hash: string
  current_hash: string
}

export interface LedgerVerifyResult {
  verified: boolean
  records_verified: number
  first_corrupted_seq: number | null
  first_corrupted_call_id: string | null
  reason: string | null
  head_hash: string
  storage_note: string
}

export interface TamperSimulationResult {
  tampered_seq: number
  call_id: string
  verify_result: LedgerVerifyResult
  restored: boolean
}

export interface BenchmarkResult {
  run_id: string
  label: string
  is_simulated: boolean
  num_calls: number
  total_turns: number
  duration_sec: number
  avg_latency_ms: number
  p50_latency_ms: number
  p95_latency_ms: number
  p99_latency_ms: number
  throughput_calls_per_sec: number
  throughput_turns_per_sec: number
  estimated_daily_capacity: number
  precision: number | null
  recall: number | null
  f1_score: number | null
  ece: number | null
  brier_score: number | null
  memory_mb: number | null
  workload_breakdown: Record<string, number>
  assumptions: Record<string, unknown>
  created_at: string
}
