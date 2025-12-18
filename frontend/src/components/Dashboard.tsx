import React, { useState, useEffect } from 'react';
import {
  Container,
  Grid,
  Box,
  Typography,
  Alert,
  Snackbar,
  Tabs,
  Tab,
  Paper
} from '@mui/material';
import { ExperimentForm } from './ExperimentForm';
import { ExperimentList } from './ExperimentList';
import { ExperimentHistory } from './ExperimentHistory';
import { ExperimentVisualization } from './ExperimentVisualization';
import { TimeSeriesVisualization } from './TimeSeriesVisualization';
import { ComparisonVisualization } from './ComparisonVisualization';
import { webSocketService } from '../services/websocket';
import { Experiment } from '../types/experiment';

interface TabPanelProps {
  children?: React.ReactNode;
  index: number;
  value: number;
}

function TabPanel(props: TabPanelProps) {
  const { children, value, index, ...other } = props;

  return (
    <div
      role="tabpanel"
      hidden={value !== index}
      id={`dashboard-tabpanel-${index}`}
      aria-labelledby={`dashboard-tab-${index}`}
      {...other}
    >
      {value === index && (
        <Box sx={{ p: 3 }}>
          {children}
        </Box>
      )}
    </div>
  );
}

export const Dashboard: React.FC = () => {
  const [tabValue, setTabValue] = useState(0);
  const [refreshTrigger, setRefreshTrigger] = useState(0);
  const [wsConnected, setWsConnected] = useState(false);
  const [notification, setNotification] = useState<{
    open: boolean;
    message: string;
    severity: 'success' | 'error' | 'info' | 'warning';
  }>({
    open: false,
    message: '',
    severity: 'info'
  });

  useEffect(() => {
    // Initialize WebSocket connection
    const initWebSocket = async () => {
      try {
        await webSocketService.connect();
        setWsConnected(true);
        
        // Subscribe to notifications
        webSocketService.subscribe('experiment_completed', (data) => {
          setNotification({
            open: true,
            message: `Experiment ${data.experiment_id?.substring(0, 8)} completed successfully!`,
            severity: 'success'
          });
          setRefreshTrigger(prev => prev + 1);
        });

        webSocketService.subscribe('experiment_failed', (data) => {
          setNotification({
            open: true,
            message: `Experiment ${data.experiment_id?.substring(0, 8)} failed: ${data.error || 'Unknown error'}`,
            severity: 'error'
          });
          setRefreshTrigger(prev => prev + 1);
        });

        webSocketService.subscribe('error', (data) => {
          setNotification({
            open: true,
            message: `System error: ${data.message || 'Unknown error'}`,
            severity: 'error'
          });
        });

      } catch (error) {
        console.error('Failed to connect to WebSocket:', error);
        setWsConnected(false);
      }
    };

    initWebSocket();

    return () => {
      webSocketService.disconnect();
    };
  }, []);

  const handleTabChange = (event: React.SyntheticEvent, newValue: number) => {
    setTabValue(newValue);
  };

  const handleExperimentCreated = (experiment: Experiment) => {
    setRefreshTrigger(prev => prev + 1);
    setNotification({
      open: true,
      message: `Experiment ${experiment.id.substring(0, 8)} created successfully!`,
      severity: 'success'
    });
  };

  const handleCloseNotification = () => {
    setNotification(prev => ({ ...prev, open: false }));
  };

  return (
    <Container maxWidth="xl">
      <Box sx={{ my: 4 }}>
        <Typography variant="h3" component="h1" gutterBottom>
          Mini SDL Platform
        </Typography>
        <Typography variant="h6" component="h2" gutterBottom color="text.secondary">
          Self-Driving Laboratory Platform Dashboard
        </Typography>

        {!wsConnected && (
          <Alert severity="warning" sx={{ mb: 2 }}>
            WebSocket connection failed. Real-time updates may not work properly.
          </Alert>
        )}

        <Paper sx={{ width: '100%', mb: 2 }}>
          <Tabs
            value={tabValue}
            onChange={handleTabChange}
            aria-label="dashboard tabs"
            sx={{ borderBottom: 1, borderColor: 'divider' }}
          >
            <Tab label="Experiments" />
            <Tab label="Visualization" />
            <Tab label="Time Series" />
            <Tab label="Comparison" />
            <Tab label="History" />
          </Tabs>

          <TabPanel value={tabValue} index={0}>
            <Grid container spacing={3}>
              <Grid item xs={12} md={4}>
                <ExperimentForm onExperimentCreated={handleExperimentCreated} />
              </Grid>
              <Grid item xs={12} md={8}>
                <ExperimentList refreshTrigger={refreshTrigger} />
              </Grid>
            </Grid>
          </TabPanel>

          <TabPanel value={tabValue} index={1}>
            <ExperimentVisualization />
          </TabPanel>

          <TabPanel value={tabValue} index={2}>
            <TimeSeriesVisualization />
          </TabPanel>

          <TabPanel value={tabValue} index={3}>
            <ComparisonVisualization />
          </TabPanel>

          <TabPanel value={tabValue} index={4}>
            <ExperimentHistory />
          </TabPanel>
        </Paper>

        <Snackbar
          open={notification.open}
          autoHideDuration={6000}
          onClose={handleCloseNotification}
        >
          <Alert
            onClose={handleCloseNotification}
            severity={notification.severity}
            sx={{ width: '100%' }}
          >
            {notification.message}
          </Alert>
        </Snackbar>
      </Box>
    </Container>
  );
};