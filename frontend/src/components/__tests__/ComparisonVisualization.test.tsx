import React from 'react';
import { render, screen } from '@testing-library/react';
import { ComparisonVisualization } from '../ComparisonVisualization';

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

describe('ComparisonVisualization Component', () => {
  test('renders comparison component', async () => {
    render(<ComparisonVisualization />);
    
    expect(screen.getByText('Experiment Comparison')).toBeInTheDocument();
    expect(screen.getByText('Compare multiple experiments and analyze group performance')).toBeInTheDocument();
  });

  test('shows info message when no experiments available', async () => {
    render(<ComparisonVisualization />);
    
    // Wait for loading to complete and check for the info message
    await screen.findByText('No completed experiments available for comparison. Run some experiments first!');
  });
});