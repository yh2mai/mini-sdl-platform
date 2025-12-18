# Mini SDL Platform Frontend

React-based dashboard for the Mini Self-Driving Laboratory Platform.

## Features

- **Experiment Management**: Create and monitor experiments with parameter input
- **Real-time Updates**: WebSocket-based live status updates
- **Experiment History**: Chronological view of all past experiments
- **Interactive Dashboard**: Tabbed interface for easy navigation
- **Material-UI Design**: Modern, responsive user interface

## Components

- `Dashboard`: Main application container with tabs
- `ExperimentForm`: Form for creating new experiments
- `ExperimentList`: Real-time list of active experiments
- `ExperimentHistory`: Historical experiment data with detailed view

## Getting Started

1. Install dependencies:
   ```bash
   npm install
   ```

2. Set up environment variables:
   ```bash
   cp .env.example .env
   ```

3. Start the development server:
   ```bash
   npm start
   ```

4. Build for production:
   ```bash
   npm run build
   ```

## API Integration

The frontend connects to the FastAPI backend at `http://localhost:8000` by default. Configure the API URL in the `.env` file:

```
REACT_APP_API_URL=http://localhost:8000
REACT_APP_WS_URL=ws://localhost:8000/ws
```

## Testing

Run tests with:
```bash
npm test
```

## Requirements Fulfilled

This implementation satisfies the following requirements:

- **4.1**: Dashboard displays current experiment status and queue information
- **4.2**: Interactive plots and visualizations using real-time data
- **4.3**: Parameter modification and experiment submission through the dashboard
- **4.6**: Chronological experiment history display
- **7.1**: Real-time progress updates through WebSocket connections
- **7.2**: Immediate reflection of experiment parameter changes