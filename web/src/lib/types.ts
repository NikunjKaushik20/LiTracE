// Mirrors core/schemas.py — only the fields the UI actually renders.

export interface ResearchDirection {
  title: string;
  description: string;
  strengths: string[];
  weaknesses: string[];
  search_queries: string[];
}

export interface SpecialistPersona {
  title: string;
  expertise_summary: string;
  key_terminology: string[];
  evaluation_conventions: string;
}

export interface DirectionProposal {
  directions: ResearchDirection[];
  specialists: SpecialistPersona[];
}

export interface Paper {
  paper_id: string;
  title: string;
  authors: string[];
  year: number | null;
  venue: string | null;
  abstract: string | null;
  url: string | null;
  citation_count: number | null;
}

export interface Finding {
  finding_id: string;
  paper_id: string;
  statement: string;
  finding_type: string;
  quote: string;
}

export interface PaperNotes {
  paper_id: string;
  methodology: string | null;
  dataset_or_population: string | null;
  citations_mentioned: string[];
}

export type ConfidenceLabel = "high" | "moderate" | "low" | "insufficient-evidence";

export interface ConfidenceScore {
  finding_id: string;
  successes: number;
  failures: number;
  lcb: number;
  label: ConfidenceLabel;
}

export interface Contradiction {
  finding_a_id: string;
  finding_b_id: string;
  explanation: string;
  evidence_a: string;
  evidence_b: string;
  confidence: string;
}

export interface ConsensusShift {
  finding_id: string;
  shift_detected: boolean;
  shift_year: number | null;
  narrative: string;
}

export interface BibliographyEntry {
  paper_id: string;
  bibtex_key: string;
  bibtex: string;
  inline_citation: string;
}

export interface PaperSections {
  abstract: string;
  introduction: string;
  related_work: string;
  proposed_approach: string;
  discussion: string;
  conclusion: string;
}

export interface EvaluationDesign {
  baselines: string[];
  metrics: string[];
  experimental_setup: string;
  validation_approach: string;
  ablation_needed: boolean;
  ablation_rationale: string;
  ablation_plan: string[];
}

export interface PreliminaryExperiment {
  runnable: boolean;
  rationale: string;
  baseline_name: string | null;
  script: string | null;
  metrics: Record<string, number> | null;
  figure_filename: string | null;
  stdout: string | null;
  error: string | null;
}

export interface PipelineRun {
  topic: string;
  direction: ResearchDirection;
  mode: "paper" | "study";
  papers: Paper[];
  findings: Finding[];
  paper_notes: PaperNotes[];
  confidence_scores: ConfidenceScore[];
  contradictions: Contradiction[];
  consensus_shifts: ConsensusShift[];
  bibliography: BibliographyEntry[];
  evaluation_design: EvaluationDesign | null;
  preliminary_experiment: PreliminaryExperiment | null;
  paper_sections: PaperSections | null;
  report_markdown: string | null;
  latex_tex_path: string | null;
  latex_pdf_path: string | null;
}

export type Stage =
  | "search"
  | "extraction"
  | "confidence"
  | "contradiction"
  | "consensus_shift"
  | "method_design"
  | "evaluation_design"
  | "experiment"
  | "writing"
  | "editing"
  | "report"
  | "latex_export";

export interface ProgressEvent {
  type: "progress";
  stage: Stage;
  status: "started" | "completed";
  message: string;
  data: Record<string, unknown>;
}

export interface DoneEvent {
  type: "done";
  data: PipelineRun;
}

export interface ErrorEvent {
  type: "error";
  message: string;
}

export type StreamEvent = ProgressEvent | DoneEvent | ErrorEvent;
