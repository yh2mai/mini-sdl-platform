import React, { useState, useEffect } from 'react';
import {
  Card,
  CardContent,
  CardHeader,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow,
  Paper,
  Chip,
  Button,
  Box,
  Alert,
  CircularProgress,
  IconButton,
  Tooltip,
  Typography
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  Stop as StopIcon,
  Visibility as ViewIcon
} from '@mui/icons-material';
import { experimentApi } from '../services/api';
import { webSocketService } from '../services/websocket';
import { Experiment, ExperimentStatus } from '../types/experiment';

interface ExperimentListProps {
  refreshTrigger?: number;
}

export const ExperimentList: React.FC<ExperimentListProps> = ({ refreshTrigger }) => {
  const [experiments, setExperiments] = useState<Experiment[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadExperiments = async () => {
    try {
      setLoading(true);
      const data = await experimentApi.getExperiments();
      setExperiments(data);
      setError(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to load experiments');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadExperiments();
  }, [refreshTrigger]);

  useEffect(() => {
    // Subscribe to WebSocket updates
    const handleExperimentUpdate = (data: any) => {
      setExperiments(prev => 
        prev.map(exp => 
          exp.id === data.experiment_id 
            ? { ...exp, status: data.status, ...data }
            : exp
        )
      );
    };

    webSocketService.subscribe('experiment_update', handleExperimentUpdate);
    webSocketService.subscribe('experiment_completed', handleExperimentUpdate);
    webSocketService.subscribe('experiment_failed', handleExperimentUpdate);

    return () => {
      webSocketService.unsubscribe('experiment_update', handleExperimentUpdate);
      webSocketService.unsubscribe('experiment_completed', handleExperimentUpdate);
      webSocketService.unsubscribe('experiment_failed', handleExperimentUpdate);
    };
  }, []);

  const handleTerminate = async (experimentId: string) => {
    try {
      await experimentApi.terminateExperiment(experimentId);
      // Update local state immediately
      setExperiments(prev =>
        prev.map(exp =>
          exp.id === experimentId
            ? { ...exp, status: ExperimentStatus.TERMINATED }
            : exp
        )
      );
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to terminate experiment');
    }
  };

  const getStatusColor = (status: ExperimentStatus) => {
    switch (status) {
      case ExperimentStatus.PENDING:
        return 'default';
      case ExperimentStatus.RUNNING:
        return 'primary';
      case ExperimentStatus.COMPLETED:
        return 'success';
      case ExperimentStatus.FAILED:
        return 'error';
      case ExperimentStatus.TERMINATED:
        return 'warning';
      default:
        return 'default';
    }
  };

  const formatDate = (dateString: string) => {
    return new Date(dateString).toLocaleString();
  };

  if (loading && experiments.length === 0) {
    return (
      <Card>
        <CardContent>
          <Box display="flex" justifyContent="center" alignItems="center" minHeight={200}>
            <CircularProgress />
          </Box>
        </CardContent>
      </Card>
    );
  }

  return (
    <Card>
      <CardHeader
        title="Active Experiments"
        action={
          <Button
            startIcon={<RefreshIcon />}
            onClick={loadExperiments}
            disabled={loading}
          >
            Refresh
          </Button>
        }
      />
      <CardContent>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {experiments.length === 0 ? (
          <Typography variant="body1" color="text.secondary" textAlign="center">
            No experiments found. Create your first experiment above.
          </Typography>
        ) : (
          <TableContainer component={Paper}>
            <Table>
              <TableHead>
                <TableRow>
                  <TableCell>ID</TableCell>
                  <TableCell>Type</TableCell>
                  <TableCell>Parameter k</TableCell>
                  <TableCell>Status</TableCell>
                  <TableCell>Created</TableCell>
                  <TableCell>Actions</TableCell>
                </TableRow>
              </TableHead>
              <TableBody>
                {experiments.map((experiment) => (
                  <TableRow key={experiment.id}>
                    <TableCell>
                      <Typography variant="body2" fontFamily="monospace">
                        {experiment.id.substring(0, 8)}...
                      </Typography>
                    </TableCell>
                    <TableCell>{experiment.experiment_type}</TableCell>
                    <TableCell>{experiment.parameters.k}</TableCell>
                    <TableCell>
                      <Chip
                        label={experiment.status}
                        color={getStatusColor(experiment.status)}
                        size="small"
                      />
                    </TableCell>
                    <TableCell>{formatDate(experiment.created_at)}</TableCell>
                    <TableCell>
                      <Box display="flex" gap={1}>
                        <Tooltip title="View Details">
                          <IconButton size="small">
                            <ViewIcon />
                          </IconButton>
                        </Tooltip>
                        {experiment.status === ExperimentStatus.RUNNING && (
                          <Tooltip title="Terminate">
                            <IconButton
                              size="small"
                              color="error"
                              onClick={() => handleTerminate(experiment.id)}
                            >
                              <StopIcon />
                            </IconButton>
                          </Tooltip>
                        )}
                      </Box>
                    </TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </TableContainer>
        )}
      </CardContent>
    </Card>
  );
};