import React from 'react';
import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { ExperimentForm } from '../ExperimentForm';
import { experimentApi } from '../../services/api';

// Mock the API service
jest.mock('../../services/api', () => ({
  experimentApi: {
    createExperiment: jest.fn()
  }
}));

const mockExperimentApi = experimentApi as jest.Mocked<typeof experimentApi>;

describe('ExperimentForm Component', () => {
  beforeEach(() => {
    jest.clearAllMocks();
  });

  test('renders form elements', () => {
    render(<ExperimentForm />);
    
    expect(screen.getByText('Create New Experiment')).toBeInTheDocument();
    expect(screen.getByLabelText('Experiment Type')).toBeInTheDocument();
    expect(screen.getByLabelText('Parameter k')).toBeInTheDocument();
    expect(screen.getByRole('button', { name: /create experiment/i })).toBeInTheDocument();
  });

  test('updates expected result when k parameter changes', async () => {
    const user = userEvent.setup();
    render(<ExperimentForm />);
    
    const kInput = screen.getByLabelText('Parameter k');
    await user.clear(kInput);
    await user.type(kInput, '5');
    
    // Expected result should be 3*5 + 6 = 21
    expect(screen.getByText('Expected result: 21')).toBeInTheDocument();
  });

  test('submits form with correct data', async () => {
    const user = userEvent.setup();
    const mockExperiment = {
      id: 'test-id',
      experiment_type: 'simulation',
      parameters: { k: 5 },
      status: 'pending' as any,
      created_at: '2023-01-01T00:00:00Z',
      created_by: 'test-user'
    };

    mockExperimentApi.createExperiment.mockResolvedValue(mockExperiment);

    render(<ExperimentForm />);
    
    const kInput = screen.getByLabelText('Parameter k');
    const submitButton = screen.getByRole('button', { name: /create experiment/i });
    
    await user.clear(kInput);
    await user.type(kInput, '5');
    await user.click(submitButton);
    
    await waitFor(() => {
      expect(mockExperimentApi.createExperiment).toHaveBeenCalledWith({
        experiment_type: 'simulation',
        parameters: { k: 5 }
      });
    });
  });

  test('displays error for invalid parameter', async () => {
    const user = userEvent.setup();
    render(<ExperimentForm />);
    
    const kInput = screen.getByLabelText('Parameter k');
    const submitButton = screen.getByRole('button', { name: /create experiment/i });
    
    await user.clear(kInput);
    await user.type(kInput, 'invalid');
    await user.click(submitButton);
    
    await waitFor(() => {
      expect(screen.getByText(/parameter k must be a valid number/i)).toBeInTheDocument();
    });
  });
});