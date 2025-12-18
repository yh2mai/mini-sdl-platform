import React, { useState, useEffect, useCallback } from 'react';
import Plot from 'react-plotly.js';
import {
  Card,
  CardContent,
  CardHeader,
  Box,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem,
  Button,
  Grid,
  Alert,
  CircularProgress,
  Switch,
  FormControlLabel,
  Chip,
  List,
  ListItem,
  ListItemText,
  ListItemSecondaryAction,
  IconButton,
  Divider,
  Paper,
  Table,
  TableBody,
  TableCell,
  TableContainer,
  TableHead,
  TableRow
} from '@mui/material';
import {
  Compare as CompareIcon,
  Refresh as RefreshIcon,
  Delete as DeleteIcon,
  Add as AddIcon
} from '@mui/icons-material';
import { experimentApi } from '../services/api';
import { webSocketService } from '../services/websocket';
import { ExperimentHistoryItem, ExperimentStatus } from '../types/experiment';

interface ComparisonGroup {
  id: string;
  name: string;
  experiments: ExperimentHistoryItem[];
  color: string;
}

interface ComparisonStats {
  mean: number;
  median: number;
  stdDev: number;
  min: number;
  max: number;
  count: number;
}

export const ComparisonVisualization: React.FC = () => {
  const [experiments, setExperiments] = useState<ExperimentHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [comparisonGroups, setComparisonGroups] = useState<ComparisonGroup[]>([]);
  const [selectedExperiments, setSelectedExperiments] = useState<Set<string>>(new Set());
  const [realTimeEnabled, setRealTimeEnabled] = useState(true);
  const [showStatistics, setShowStatistics] = useState(true);

  const colors = [
    '#2196f3', '#4caf50', '#ff9800', '#f44336', '#9c27b0',
    '#00bcd4', '#8bc34a', '#ffc107', '#e91e63', '#3f51b5'
  ];

  const loadExperiments = useCallback(async () => {
    try {
      setLoading(true);
      const data = await experimentApi.getExperimentHistory();
      setExperiments(data);
      setError(null);
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to load experiments');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadExperiments();
  }, [loadExperiments]);

  // WebSocket real-time updates
  useEffect(() => {
    if (!realTimeEnabled) return;

    const handleExperimentUpdate = () => {
      loadExperiments();
    };

    webSocketService.subscribe('experiment_completed', handleExperimentUpdate);
    webSocketService.subscribe('experiment_failed', handleExperimentUpdate);

    return () => {
      webSocketService.unsubscribe('experiment_completed', handleExperimentUpdate);
      webSocketService.unsubscribe('experiment_failed', handleExperimentUpdate);
    };
  }, [realTimeEnabled, loadExperiments]);

  const createComparisonGroup = () => {
    if (selectedExperiments.size === 0) return;

    const selectedExpList = experiments.filter(exp => selectedExperiments.has(exp.id));
    const newGroup: ComparisonGroup = {
      id: `group-${Date.now()}`,
      name: `Group ${comparisonGroups.length + 1}`,
      experiments: selectedExpList,
      color: colors[comparisonGroups.length % colors.length]
    };

    setComparisonGroups(prev => [...prev, newGroup]);
    setSelectedExperiments(new Set());
  };

  const removeComparisonGroup = (groupId: string) => {
    setComparisonGroups(prev => prev.filter(group => group.id !== groupId));
  };

  const handleExperimentSelection = (experimentId: string, selected: boolean) => {
    setSelectedExperiments(prev => {
      const newSet = new Set(prev);
      if (selected) {
        newSet.add(experimentId);
      } else {
        newSet.delete(experimentId);
      }
      return newSet;
    });
  };

  const calculateGroupStats = (group: ComparisonGroup): ComparisonStats => {
    const completedExperiments = group.experiments.filter(exp => 
      exp.status === ExperimentStatus.COMPLETED && exp.result
    );
    
    if (completedExperiments.length === 0) {
      return { mean: 0, median: 0, stdDev: 0, min: 0, max: 0, count: 0 };
    }

    const values = completedExperiments.map(exp => exp.result!.result_value);
    values.sort((a, b) => a - b);

    const mean = values.reduce((sum, val) => sum + val, 0) / values.length;
    const median = values.length % 2 === 0 
      ? (values[values.length / 2 - 1] + values[values.length / 2]) / 2
      : values[Math.floor(values.length / 2)];
    
    const variance = values.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / values.length;
    const stdDev = Math.sqrt(variance);

    return {
      mean,
      median,
      stdDev,
      min: Math.min(...values),
      max: Math.max(...values),
      count: values.length
    };
  };

  const createComparisonPlotData = () => {
    return comparisonGroups.flatMap(group => {
      const completedExperiments = group.experiments.filter(exp => 
        exp.status === ExperimentStatus.COMPLETED && exp.result
      );

      return {
        x: completedExperiments.map(exp => exp.parameters.k),
        y: completedExperiments.map(exp => exp.result!.result_value),
        mode: 'markers' as const,
        type: 'scatter' as const,
        name: group.name,
        marker: {
          color: group.color,
          size: 10,
          line: { width: 1, color: '#ffffff' }
        },
        text: completedExperiments.map(exp => 
          `Group: ${group.name}<br>` +
          `ID: ${exp.id.substring(0, 8)}<br>` +
          `k: ${exp.parameters.k}<br>` +
          `Result: ${exp.result!.result_value}<br>` +
          `Time: ${exp.result!.execution_time.toFixed(3)}s`
        ),
        hovertemplate: '%{text}<extra></extra>'
      };
    });
  };

  const createBoxPlotData = () => {
    return comparisonGroups.map(group => {
      const completedExperiments = group.experiments.filter(exp => 
        exp.status === ExperimentStatus.COMPLETED && exp.result
      );

      return {
        y: completedExperiments.map(exp => exp.result!.result_value),
        type: 'box' as const,
        name: group.name,
        marker: { color: group.color },
        boxpoints: 'all' as const,
        jitter: 0.3,
        pointpos: -1.8
      };
    });
  };

  if (loading) {
    return (
      <Card>
        <CardContent>
          <Box display="flex" justifyContent="center" alignItems="center" minHeight={400}>
            <CircularProgress />
          </Box>
        </CardContent>
      </Card>
    );
  }

  const completedExperiments = experiments.filter(exp => 
    exp.status === ExperimentStatus.COMPLETED && exp.result
  );

  return (
    <Card>
      <CardHeader
        title={
          <Box display="flex" alignItems="center" gap={1}>
            <CompareIcon />
            <Typography variant="h6">Experiment Comparison</Typography>
          </Box>
        }
        subheader="Compare multiple experiments and analyze group performance"
        action={
          <Box display="flex" gap={1}>
            <FormControlLabel
              control={
                <Switch
                  checked={realTimeEnabled}
                  onChange={(e) => setRealTimeEnabled(e.target.checked)}
                  size="small"
                />
              }
              label="Real-time"
            />
            <Button
              startIcon={<RefreshIcon />}
              onClick={loadExperiments}
              disabled={loading}
              size="small"
            >
              Refresh
            </Button>
          </Box>
        }
      />
      <CardContent>
        {error && (
          <Alert severity="error" sx={{ mb: 2 }}>
            {error}
          </Alert>
        )}

        {completedExperiments.length === 0 ? (
          <Alert severity="info">
            No completed experiments available for comparison. Run some experiments first!
          </Alert>
        ) : (
          <Grid container spacing={3}>
            {/* Experiment Selection */}
            <Grid item xs={12} md={4}>
              <Paper sx={{ p: 2, height: 'fit-content' }}>
                <Typography variant="h6" gutterBottom>
                  Select Experiments
                </Typography>
                <Box sx={{ maxHeight: 300, overflow: 'auto', mb: 2 }}>
                  <List dense>
                    {completedExperiments.map((exp) => (
                      <ListItem key={exp.id} dense>
                        <ListItemText
                          primary={
                            <Typography variant="body2" fontFamily="monospace">
                              {exp.id.substring(0, 8)}...
                            </Typography>
                          }
                          secondary={`k=${exp.parameters.k}, result=${exp.result!.result_value}`}
                        />
                        <ListItemSecondaryAction>
                          <Switch
                            edge="end"
                            checked={selectedExperiments.has(exp.id)}
                            onChange={(e) => handleExperimentSelection(exp.id, e.target.checked)}
                            size="small"
                          />
                        </ListItemSecondaryAction>
                      </ListItem>
                    ))}
                  </List>
                </Box>
                <Button
                  startIcon={<AddIcon />}
                  onClick={createComparisonGroup}
                  disabled={selectedExperiments.size === 0}
                  variant="contained"
                  fullWidth
                  size="small"
                >
                  Create Group ({selectedExperiments.size})
                </Button>
              </Paper>

              {/* Comparison Groups */}
              {comparisonGroups.length > 0 && (
                <Paper sx={{ p: 2, mt: 2 }}>
                  <Typography variant="h6" gutterBottom>
                    Comparison Groups
                  </Typography>
                  <List dense>
                    {comparisonGroups.map((group) => (
                      <ListItem key={group.id} dense>
                        <Box
                          sx={{
                            width: 16,
                            height: 16,
                            backgroundColor: group.color,
                            borderRadius: '50%',
                            mr: 1
                          }}
                        />
                        <ListItemText
                          primary={group.name}
                          secondary={`${group.experiments.length} experiments`}
                        />
                        <ListItemSecondaryAction>
                          <IconButton
                            edge="end"
                            onClick={() => removeComparisonGroup(group.id)}
                            size="small"
                          >
                            <DeleteIcon />
                          </IconButton>
                        </ListItemSecondaryAction>
                      </ListItem>
                    ))}
                  </List>
                </Paper>
              )}
            </Grid>

            {/* Visualization */}
            <Grid item xs={12} md={8}>
              {comparisonGroups.length === 0 ? (
                <Alert severity="info">
                  Create comparison groups to visualize experiment differences.
                </Alert>
              ) : (
                <Box>
                  {/* Controls */}
                  <Box display="flex" gap={2} alignItems="center" mb={2}>
                    <FormControlLabel
                      control={
                        <Switch
                          checked={showStatistics}
                          onChange={(e) => setShowStatistics(e.target.checked)}
                          size="small"
                        />
                      }
                      label="Statistics"
                    />
                  </Box>

                  {/* Scatter Plot */}
                  <Box sx={{ height: 400, mb: 3 }}>
                    <Plot
                      data={createComparisonPlotData()}
                      layout={{
                        title: 'Group Comparison: k vs Result Value',
                        xaxis: { 
                          title: 'Parameter k',
                          gridcolor: '#e0e0e0'
                        },
                        yaxis: { 
                          title: 'Result Value',
                          gridcolor: '#e0e0e0'
                        },
                        hovermode: 'closest',
                        showlegend: true,
                        legend: { x: 0, y: 1 },
                        plot_bgcolor: '#fafafa',
                        paper_bgcolor: 'white',
                        margin: { l: 60, r: 20, t: 60, b: 60 }
                      }}
                      style={{ width: '100%', height: '100%' }}
                      config={{
                        displayModeBar: true,
                        displaylogo: false,
                        modeBarButtonsToRemove: ['pan2d', 'lasso2d']
                      }}
                    />
                  </Box>

                  {/* Box Plot */}
                  <Box sx={{ height: 300, mb: 3 }}>
                    <Plot
                      data={createBoxPlotData()}
                      layout={{
                        title: 'Distribution Comparison',
                        yaxis: { 
                          title: 'Result Value',
                          gridcolor: '#e0e0e0'
                        },
                        showlegend: false,
                        plot_bgcolor: '#fafafa',
                        paper_bgcolor: 'white',
                        margin: { l: 60, r: 20, t: 60, b: 60 }
                      }}
                      style={{ width: '100%', height: '100%' }}
                      config={{
                        displayModeBar: true,
                        displaylogo: false,
                        modeBarButtonsToRemove: ['pan2d', 'lasso2d']
                      }}
                    />
                  </Box>

                  {/* Statistics Table */}
                  {showStatistics && (
                    <TableContainer component={Paper}>
                      <Table size="small">
                        <TableHead>
                          <TableRow>
                            <TableCell>Group</TableCell>
                            <TableCell align="right">Count</TableCell>
                            <TableCell align="right">Mean</TableCell>
                            <TableCell align="right">Median</TableCell>
                            <TableCell align="right">Std Dev</TableCell>
                            <TableCell align="right">Min</TableCell>
                            <TableCell align="right">Max</TableCell>
                          </TableRow>
                        </TableHead>
                        <TableBody>
                          {comparisonGroups.map((group) => {
                            const stats = calculateGroupStats(group);
                            return (
                              <TableRow key={group.id}>
                                <TableCell>
                                  <Box display="flex" alignItems="center" gap={1}>
                                    <Box
                                      sx={{
                                        width: 12,
                                        height: 12,
                                        backgroundColor: group.color,
                                        borderRadius: '50%'
                                      }}
                                    />
                                    {group.name}
                                  </Box>
                                </TableCell>
                                <TableCell align="right">{stats.count}</TableCell>
                                <TableCell align="right">{stats.mean.toFixed(2)}</TableCell>
                                <TableCell align="right">{stats.median.toFixed(2)}</TableCell>
                                <TableCell align="right">{stats.stdDev.toFixed(2)}</TableCell>
                                <TableCell align="right">{stats.min.toFixed(2)}</TableCell>
                                <TableCell align="right">{stats.max.toFixed(2)}</TableCell>
                              </TableRow>
                            );
                          })}
                        </TableBody>
                      </Table>
                    </TableContainer>
                  )}
                </Box>
              )}
            </Grid>
          </Grid>
        )}
      </CardContent>
    </Card>
  );
};