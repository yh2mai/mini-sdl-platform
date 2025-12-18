export interface Experiment {
  id: string;
  experiment_type: string;
  parameters: {
    k: number;
    [key: string]: any;
  };
  status: ExperimentStatus;
  created_at: string;
  started_at?: string;
  completed_at?: string;
  created_by: string;
}

export interface ExperimentResult {
  experiment_id: string;
  input_parameter_k: number;
  result_value: number;
  execution_time: number;
  metadata: Record<string, any>;
  created_at: string;
}

export interface OptimizationSuggestion {
  suggested_k: number;
  confidence_score: number;
  expected_result: number;
  reasoning: string;
  created_at: string;
}

export enum ExperimentStatus {
  PENDING = 'pending',
  RUNNING = 'running',
  COMPLETED = 'completed',
  FAILED = 'failed',
  TERMINATED = 'terminated'
}

export interface CreateExperimentRequest {
  experiment_type: string;
  parameters: {
    k: number;
  };
}

export interface ExperimentHistoryItem extends Experiment {
  result?: ExperimentResult;
}