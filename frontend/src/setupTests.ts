// jest-dom adds custom jest matchers for asserting on DOM nodes.
// allows you to do things like:
// expect(element).toBeInTheDocument()
// learn more: https://github.com/testing-library/jest-dom
import '@testing-library/jest-dom';

// Mock Plotly.js for tests
jest.mock('react-plotly.js', () => {
  const React = require('react');
  return function MockPlot(props: any) {
    return React.createElement('div', {
      'data-testid': 'mock-plot',
      'data-plot-data': JSON.stringify(props.data)
    });
  };
});

// Mock URL.createObjectURL for Plotly.js
Object.defineProperty(window.URL, 'createObjectURL', {
  writable: true,
  value: jest.fn(() => 'mock-url'),
});

// Mock WebSocket for tests
global.WebSocket = jest.fn(() => ({
  addEventListener: jest.fn(),
  removeEventListener: jest.fn(),
  send: jest.fn(),
  close: jest.fn(),
  readyState: 1,
})) as any;