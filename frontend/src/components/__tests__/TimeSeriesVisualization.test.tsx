import React from 'react';
import { render, screen } from '@testing-library/react';
import { TimeSeriesVisualization } from '../TimeSeriesVisualization';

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

describe('TimeSeriesVisualization Component', () => {
  test('renders time series component', async () => {
    render(<TimeSeriesVisualization />);
    
    expect(screen.getByText('Time Series Analysis')).toBeInTheDocument();
    expect(screen.getByText('Trend analysis and temporal patterns in experiment data')).toBeInTheDocument();
  });

  test('shows info message when no data available', async () => {
    render(<TimeSeriesVisualization />);
    
    // Wait for loading to complete and check for the info message
    await screen.findByText('No data available for the selected metric and time range.');
  });
});