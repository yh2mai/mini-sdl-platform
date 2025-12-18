import React from 'react';
import { render, screen } from '@testing-library/react';
import { Dashboard } from '../Dashboard';

// Mock the WebSocket service
jest.mock('../../services/websocket', () => ({
  webSocketService: {
    connect: jest.fn().mockResolvedValue(undefined),
    subscribe: jest.fn(),
    unsubscribe: jest.fn(),
    disconnect: jest.fn(),
    isConnected: jest.fn().mockReturnValue(false)
  }
}));

// Mock the API service
jest.mock('../../services/api', () => ({
  experimentApi: {
    getExperiments: jest.fn().mockResolvedValue([]),
    getExperimentHistory: jest.fn().mockResolvedValue([])
  }
}));

describe('Dashboard Component', () => {
  test('renders dashboard title', () => {
    render(<Dashboard />);
    expect(screen.getByText('Mini SDL Platform')).toBeInTheDocument();
    expect(screen.getByText('Self-Driving Laboratory Platform Dashboard')).toBeInTheDocument();
  });

  test('renders experiment tabs', () => {
    render(<Dashboard />);
    expect(screen.getByText('Experiments')).toBeInTheDocument();
    expect(screen.getByText('History')).toBeInTheDocument();
  });

  test('renders experiment form', () => {
    render(<Dashboard />);
    expect(screen.getByText('Create New Experiment')).toBeInTheDocument();
    expect(screen.getByLabelText('Parameter k')).toBeInTheDocument();
  });
});