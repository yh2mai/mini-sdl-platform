import axios from 'axios';
import { Experiment, ExperimentResult, CreateExperimentRequest, OptimizationSuggestion, ExperimentHistoryItem } from '../types/experiment';

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

export const experimentApi = {
  // Create a new experiment
  createExperiment: async (request: CreateExperimentRequest): Promise<Experiment> => {
    const response = await api.post('/experiments', request);
    return response.data;
  },

  // Get experiment by ID
  getExperiment: async (id: string): Promise<Experiment> => {
    const response = await api.get(`/experiments/${id}`);
    return response.data;
  },

  // Get all experiments
  getExperiments: async (): Promise<Experiment[]> => {
    const response = await api.get('/experiments');
    return response.data;
  },

  // Get experiment history (chronological list)
  getExperimentHistory: async (): Promise<ExperimentHistoryItem[]> => {
    const response = await api.get('/experiments/history');
    return response.data;
  },

  // Terminate an experiment
  terminateExperiment: async (id: string): Promise<void> => {
    await api.post(`/experiments/${id}/terminate`);
  },

  // Get AI optimization suggestions
  getOptimizationSuggestions: async (): Promise<OptimizationSuggestion[]> => {
    const response = await api.get('/optimization/suggestions');
    return response.data;
  },

  // Get experiment result
  getExperimentResult: async (experimentId: string): Promise<ExperimentResult> => {
    const response = await api.get(`/experiments/${experimentId}/result`);
    return response.data;
  }
};

export default api;