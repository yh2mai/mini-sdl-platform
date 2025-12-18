import React, { useState, useEffect } from 'react';
import {
  Card,
  CardContent,
  CardHeader,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableRow,
  Paper,
  Chip,
  Button,
  Box,
  Alert,
  CircularProgress,
  Typography,
  Accordion,
  AccordionSummary,
  AccordionDetails
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  ExpandMore as ExpandMoreIcon
} from '@mui/icons-material';
import { experimentApi } from '../services/api';
import { ExperimentHistoryItem, ExperimentStatus } from '../types/experiment';

export const ExperimentHistory: React.FC = () => {
  const [history, setHistory] = useState<ExperimentHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadHistory = async () => {
    try {
      setLoading(true);
      const data = await experimentApi.getExperimentHistory();
      setHistory(data);
      setError(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to load experiment history');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadHistory();
  }, []);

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

  const calculateExpectedResult = (k: number) => {
    return 3 * k + 6;
  };

  if (loading) {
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
        title="Experiment History"
        subheader="Chronological list of all experiments with results"
        action={
          <Button
            startIcon={<RefreshIcon />}
            onClick={loadHistory}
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

        {history.length === 0 ? (
          <Typography variant="body1" color="text.secondary" textAlign="center">
            No experiment history available.
          </Typography>
        ) : (
          <Box>
            {history.map((item, index) => (
              <Accordion key={item.id} sx={{ mb: 1 }}>
                <AccordionSummary expandIcon={<ExpandMoreIcon />}>
                  <Box display="flex" alignItems="center" gap={2} width="100%">
                    <Typography variant="h6">
                      #{history.length - index}
                    </Typography>
                    <Typography variant="body1" fontFamily="monospace">
                      {item.id.substring(0, 8)}...
                    </Typography>
                    <Chip
                      label={item.status}
                      color={getStatusColor(item.status)}
                      size="small"
                    />
                    <Typography variant="body2" color="text.secondary">
                      k = {item.parameters.k}
                    </Typography>
                    <Typography variant="body2" color="text.secondary" sx={{ ml: 'auto' }}>
                      {formatDate(item.created_at)}
                    </Typography>
                  </Box>
                </AccordionSummary>
                <AccordionDetails>
                  <TableContainer component={Paper} variant="outlined">
                    <Table size="small">
                      <TableBody>
                        <TableRow>
                          <TableCell><strong>Experiment ID</strong></TableCell>
                          <TableCell>{item.id}</TableCell>
                        </TableRow>
                        <TableRow>
                          <TableCell><strong>Type</strong></TableCell>
                          <TableCell>{item.experiment_type}</TableCell>
                        </TableRow>
                        <TableRow>
                          <TableCell><strong>Parameter k</strong></TableCell>
                          <TableCell>{item.parameters.k}</TableCell>
                        </TableRow>
                        <TableRow>
                          <TableCell><strong>Expected Result</strong></TableCell>
                          <TableCell>{calculateExpectedResult(item.parameters.k)}</TableCell>
                        </TableRow>
                        {item.result && (
                          <>
                            <TableRow>
                              <TableCell><strong>Actual Result</strong></TableCell>
                              <TableCell>
                                {item.result.result_value}
                                {item.result.result_value === calculateExpectedResult(item.parameters.k) ? 
                                  ' ✓' : ' ⚠️'}
                              </TableCell>
                            </TableRow>
                            <TableRow>
                              <TableCell><strong>Execution Time</strong></TableCell>
                              <TableCell>{item.result.execution_time.toFixed(3)}s</TableCell>
                            </TableRow>
                          </>
                        )}
                        <TableRow>
                          <TableCell><strong>Status</strong></TableCell>
                          <TableCell>
                            <Chip
                              label={item.status}
                              color={getStatusColor(item.status)}
                              size="small"
                            />
                          </TableCell>
                        </TableRow>
                        <TableRow>
                          <TableCell><strong>Created</strong></TableCell>
                          <TableCell>{formatDate(item.created_at)}</TableCell>
                        </TableRow>
                        {item.started_at && (
                          <TableRow>
                            <TableCell><strong>Started</strong></TableCell>
                            <TableCell>{formatDate(item.started_at)}</TableCell>
                          </TableRow>
                        )}
                        {item.completed_at && (
                          <TableRow>
                            <TableCell><strong>Completed</strong></TableCell>
                            <TableCell>{formatDate(item.completed_at)}</TableCell>
                          </TableRow>
                        )}
                        <TableRow>
                          <TableCell><strong>Created By</strong></TableCell>
                          <TableCell>{item.created_by}</TableCell>
                        </TableRow>
                      </TableBody>
                    </Table>
                  </TableContainer>
                </AccordionDetails>
              </Accordion>
            ))}
          </Box>
        )}
      </CardContent>
    </Card>
  );
};