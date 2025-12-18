import React from 'react';
import { render, screen } from '@testing-library/react';
import { ExperimentVisualization } from '../ExperimentVisualization';

// Mock the API service
jest.mock('../../services/api', () => ({
  experimentApi: {
    getExperimentHistory: jest.fn(() => Promise.resolve([])),
  },
}));

// Mock the WebSocket service
jest.mock('../../services/websocket', () => ({
  webSocketService: {
    subscribe: jest.fn(),
    unsubscribe: jest.fn(),
  },
}));

describe('ExperimentVisualization Component', () => {
  test('renders visualization component', async () => {
    render(<ExperimentVisualization />);
    
    expect(screen.getByText('Experiment Visualization')).toBeInTheDocument();
    expect(screen.getByText('Interactive charts with real-time updates and comparison tools')).toBeInTheDocument();
  });

  test('shows info message when no experiments available', async () => {
    render(<ExperimentVisualization />);
    
    // Wait for loading to complete and check for the info message
    await screen.findByText('No completed experiments available for visualization. Run some experiments first!');
  });
});