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
  Chip,
  Button,
  Grid,
  Alert,
  CircularProgress,
  Switch,
  FormControlLabel,
  Checkbox,
  FormGroup,
  Divider
} from '@mui/material';
import {
  Refresh as RefreshIcon,
  TrendingUp as TrendingUpIcon,
  Compare as CompareIcon
} from '@mui/icons-material';
import { experimentApi } from '../services/api';
import { webSocketService } from '../services/websocket';
import { ExperimentHistoryItem, ExperimentStatus } from '../types/experiment';

interface ChartData {
  x: number[];
  y: number[];
  text: string[];
  ids: string[];
  colors: string[];
  timestamps: string[];
}

export const ExperimentVisualization: React.FC = () => {
  const [experiments, setExperiments] = useState<ExperimentHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [chartType, setChartType] = useState<'scatter' | 'line' | 'bar'>('scatter');
  const [realTimeEnabled, setRealTimeEnabled] = useState(true);
  const [selectedExperiments, setSelectedExperiments] = useState<Set<string>>(new Set());
  const [showTrendLine, setShowTrendLine] = useState(true);
  const [showExpectedLine, setShowExpectedLine] = useState(true);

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

  const getStatusColor = (status: ExperimentStatus): string => {
    switch (status) {
      case ExperimentStatus.COMPLETED:
        return '#4caf50';
      case ExperimentStatus.FAILED:
        return '#f44336';
      case ExperimentStatus.RUNNING:
        return '#2196f3';
      case ExperimentStatus.PENDING:
        return '#ff9800';
      case ExperimentStatus.TERMINATED:
        return '#9e9e9e';
      default:
        return '#757575';
    }
  };

  const prepareChartData = (): ChartData => {
    const completedExperiments = experiments.filter(exp => 
      exp.status === ExperimentStatus.COMPLETED && exp.result
    );

    const filteredExperiments = selectedExperiments.size > 0 
      ? completedExperiments.filter(exp => selectedExperiments.has(exp.id))
      : completedExperiments;

    return {
      x: filteredExperiments.map(exp => exp.parameters.k),
      y: filteredExperiments.map(exp => exp.result!.result_value),
      text: filteredExperiments.map(exp => 
        `ID: ${exp.id.substring(0, 8)}<br>` +
        `k: ${exp.parameters.k}<br>` +
        `Result: ${exp.result!.result_value}<br>` +
        `Time: ${exp.result!.execution_time.toFixed(3)}s<br>` +
        `Status: ${exp.status}`
      ),
      ids: filteredExperiments.map(exp => exp.id),
      colors: filteredExperiments.map(exp => getStatusColor(exp.status)),
      timestamps: filteredExperiments.map(exp => exp.created_at)
    };
  };

  const generateExpectedLine = () => {
    if (!showExpectedLine) return null;
    
    const minK = Math.min(...experiments.map(exp => exp.parameters.k));
    const maxK = Math.max(...experiments.map(exp => exp.parameters.k));
    const kRange = Array.from({ length: 100 }, (_, i) => 
      minK + (maxK - minK) * i / 99
    );
    
    return {
      x: kRange,
      y: kRange.map(k => 3 * k + 6),
      mode: 'lines' as const,
      type: 'scatter' as const,
      name: 'Expected (3k + 6)',
      line: { color: '#ff5722', dash: 'dash' as const, width: 2 },
      hovertemplate: 'k: %{x}<br>Expected: %{y}<extra></extra>'
    };
  };

  const generateTrendLine = () => {
    if (!showTrendLine) return null;
    
    const chartData = prepareChartData();
    if (chartData.x.length < 2) return null;

    // Simple linear regression
    const n = chartData.x.length;
    const sumX = chartData.x.reduce((a, b) => a + b, 0);
    const sumY = chartData.y.reduce((a, b) => a + b, 0);
    const sumXY = chartData.x.reduce((sum, x, i) => sum + x * chartData.y[i], 0);
    const sumXX = chartData.x.reduce((sum, x) => sum + x * x, 0);

    const slope = (n * sumXY - sumX * sumY) / (n * sumXX - sumX * sumX);
    const intercept = (sumY - slope * sumX) / n;

    const minX = Math.min(...chartData.x);
    const maxX = Math.max(...chartData.x);
    
    return {
      x: [minX, maxX],
      y: [slope * minX + intercept, slope * maxX + intercept],
      mode: 'lines' as const,
      type: 'scatter' as const,
      name: `Trend (y = ${slope.toFixed(2)}x + ${intercept.toFixed(2)})`,
      line: { color: '#9c27b0', width: 2 },
      hovertemplate: 'Trend Line<extra></extra>'
    };
  };

  const createPlotData = () => {
    const chartData = prepareChartData();
    
    const mainTrace: any = {
      x: chartData.x,
      y: chartData.y,
      mode: chartType === 'line' ? 'lines+markers' as const : 'markers' as const,
      type: chartType === 'bar' ? 'bar' as const : 'scatter' as const,
      name: 'Experiments',
      text: chartData.text,
      hovertemplate: '%{text}<extra></extra>',
      marker: {
        color: chartData.colors,
        size: 10,
        line: { width: 1, color: '#ffffff' }
      }
    };

    const traces: any[] = [mainTrace];
    
    const expectedLine = generateExpectedLine();
    if (expectedLine) traces.push(expectedLine);
    
    const trendLine = generateTrendLine();
    if (trendLine) traces.push(trendLine);

    return traces;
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

  const clearSelection = () => {
    setSelectedExperiments(new Set());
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
            <TrendingUpIcon />
            <Typography variant="h6">Experiment Visualization</Typography>
          </Box>
        }
        subheader="Interactive charts with real-time updates and comparison tools"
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
            No completed experiments available for visualization. Run some experiments first!
          </Alert>
        ) : (
          <Grid container spacing={3}>
            {/* Controls */}
            <Grid item xs={12}>
              <Box display="flex" gap={2} alignItems="center" flexWrap="wrap">
                <FormControl size="small" sx={{ minWidth: 120 }}>
                  <InputLabel>Chart Type</InputLabel>
                  <Select
                    value={chartType}
                    label="Chart Type"
                    onChange={(e) => setChartType(e.target.value as any)}
                  >
                    <MenuItem value="scatter">Scatter</MenuItem>
                    <MenuItem value="line">Line</MenuItem>
                    <MenuItem value="bar">Bar</MenuItem>
                  </Select>
                </FormControl>

                <FormControlLabel
                  control={
                    <Checkbox
                      checked={showExpectedLine}
                      onChange={(e) => setShowExpectedLine(e.target.checked)}
                    />
                  }
                  label="Expected Line"
                />

                <FormControlLabel
                  control={
                    <Checkbox
                      checked={showTrendLine}
                      onChange={(e) => setShowTrendLine(e.target.checked)}
                    />
                  }
                  label="Trend Line"
                />

                {selectedExperiments.size > 0 && (
                  <>
                    <Chip
                      icon={<CompareIcon />}
                      label={`${selectedExperiments.size} selected`}
                      onDelete={clearSelection}
                      color="primary"
                    />
                  </>
                )}
              </Box>
            </Grid>

            {/* Main Chart */}
            <Grid item xs={12} lg={8}>
              <Box sx={{ height: 500 }}>
                <Plot
                  data={createPlotData()}
                  layout={{
                    title: 'Experiment Results: k vs Result Value',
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
            </Grid>

            {/* Experiment Selection Panel */}
            <Grid item xs={12} lg={4}>
              <Card variant="outlined">
                <CardHeader
                  title="Experiment Comparison"
                  subheader="Select experiments to compare"
                />
                <CardContent>
                  <FormGroup sx={{ maxHeight: 400, overflow: 'auto' }}>
                    {completedExperiments.map((exp) => (
                      <FormControlLabel
                        key={exp.id}
                        control={
                          <Checkbox
                            checked={selectedExperiments.has(exp.id)}
                            onChange={(e) => handleExperimentSelection(exp.id, e.target.checked)}
                          />
                        }
                        label={
                          <Box>
                            <Typography variant="body2" fontFamily="monospace">
                              {exp.id.substring(0, 8)}...
                            </Typography>
                            <Typography variant="caption" color="text.secondary">
                              k={exp.parameters.k}, result={exp.result!.result_value}
                            </Typography>
                          </Box>
                        }
                      />
                    ))}
                  </FormGroup>
                  
                  {selectedExperiments.size > 0 && (
                    <>
                      <Divider sx={{ my: 2 }} />
                      <Button
                        variant="outlined"
                        size="small"
                        onClick={clearSelection}
                        fullWidth
                      >
                        Clear Selection
                      </Button>
                    </>
                  )}
                </CardContent>
              </Card>
            </Grid>
          </Grid>
        )}
      </CardContent>
    </Card>
  );
};