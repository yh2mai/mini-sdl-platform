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
  Chip
} from '@mui/material';
import {
  Timeline as TimelineIcon,
  Refresh as RefreshIcon
} from '@mui/icons-material';
import { experimentApi } from '../services/api';
import { webSocketService } from '../services/websocket';
import { ExperimentHistoryItem, ExperimentStatus } from '../types/experiment';

interface TimeSeriesMetric {
  key: string;
  label: string;
  getValue: (exp: ExperimentHistoryItem) => number | null;
  color: string;
}

export const TimeSeriesVisualization: React.FC = () => {
  const [experiments, setExperiments] = useState<ExperimentHistoryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [selectedMetric, setSelectedMetric] = useState<string>('result_value');
  const [realTimeEnabled, setRealTimeEnabled] = useState(true);
  const [timeRange, setTimeRange] = useState<'1h' | '6h' | '24h' | 'all'>('all');

  const metrics: TimeSeriesMetric[] = [
    {
      key: 'result_value',
      label: 'Result Value',
      getValue: (exp) => exp.result?.result_value || null,
      color: '#2196f3'
    },
    {
      key: 'parameter_k',
      label: 'Parameter k',
      getValue: (exp) => exp.parameters.k,
      color: '#4caf50'
    },
    {
      key: 'execution_time',
      label: 'Execution Time (s)',
      getValue: (exp) => exp.result?.execution_time || null,
      color: '#ff9800'
    },
    {
      key: 'deviation',
      label: 'Deviation from Expected',
      getValue: (exp) => {
        if (!exp.result) return null;
        const expected = 3 * exp.parameters.k + 6;
        return Math.abs(exp.result.result_value - expected);
      },
      color: '#f44336'
    }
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

  const filterExperimentsByTimeRange = (experiments: ExperimentHistoryItem[]) => {
    if (timeRange === 'all') return experiments;

    const now = new Date();
    const cutoff = new Date();
    
    switch (timeRange) {
      case '1h':
        cutoff.setHours(now.getHours() - 1);
        break;
      case '6h':
        cutoff.setHours(now.getHours() - 6);
        break;
      case '24h':
        cutoff.setDate(now.getDate() - 1);
        break;
    }

    return experiments.filter(exp => new Date(exp.created_at) >= cutoff);
  };

  const createTimeSeriesData = () => {
    const filteredExperiments = filterExperimentsByTimeRange(experiments);
    const completedExperiments = filteredExperiments.filter(exp => 
      exp.status === ExperimentStatus.COMPLETED
    );

    const selectedMetricObj = metrics.find(m => m.key === selectedMetric);
    if (!selectedMetricObj) return [];

    const validExperiments = completedExperiments.filter(exp => {
      const value = selectedMetricObj.getValue(exp);
      return value !== null && value !== undefined;
    });

    if (validExperiments.length === 0) return [];

    const timestamps = validExperiments.map(exp => new Date(exp.created_at));
    const values = validExperiments.map(exp => selectedMetricObj.getValue(exp)!);
    const hoverText = validExperiments.map(exp => 
      `ID: ${exp.id.substring(0, 8)}<br>` +
      `Time: ${new Date(exp.created_at).toLocaleString()}<br>` +
      `k: ${exp.parameters.k}<br>` +
      `${selectedMetricObj.label}: ${selectedMetricObj.getValue(exp)}<br>` +
      `Status: ${exp.status}`
    );

    return [{
      x: timestamps,
      y: values,
      mode: 'lines+markers' as const,
      type: 'scatter' as const,
      name: selectedMetricObj.label,
      line: { color: selectedMetricObj.color, width: 2 },
      marker: { 
        color: selectedMetricObj.color, 
        size: 8,
        line: { width: 1, color: '#ffffff' }
      },
      text: hoverText,
      hovertemplate: '%{text}<extra></extra>'
    }];
  };

  const createMovingAverageTrace = () => {
    const data = createTimeSeriesData();
    if (data.length === 0 || !data[0].y || data[0].y.length < 5) return null;

    const windowSize = Math.min(5, Math.floor(data[0].y.length / 3));
    const movingAvg: number[] = [];
    const timestamps: Date[] = [];

    for (let i = windowSize - 1; i < data[0].y.length; i++) {
      const window = data[0].y.slice(i - windowSize + 1, i + 1) as number[];
      const avg = window.reduce((sum, val) => sum + val, 0) / windowSize;
      movingAvg.push(avg);
      timestamps.push(data[0].x[i] as Date);
    }

    return {
      x: timestamps,
      y: movingAvg,
      mode: 'lines' as const,
      type: 'scatter' as const,
      name: `${windowSize}-point Moving Average`,
      line: { color: '#9c27b0', width: 2, dash: 'dash' as const },
      hovertemplate: 'Moving Avg: %{y:.2f}<extra></extra>'
    };
  };

  const calculateTrendStats = () => {
    const data = createTimeSeriesData();
    if (data.length === 0 || !data[0].y || data[0].y.length < 2) return null;

    const values = data[0].y as number[];
    const n = values.length;
    
    // Calculate basic statistics
    const mean = values.reduce((sum, val) => sum + val, 0) / n;
    const variance = values.reduce((sum, val) => sum + Math.pow(val - mean, 2), 0) / n;
    const stdDev = Math.sqrt(variance);
    
    // Calculate trend (simple linear regression slope)
    const indices = Array.from({ length: n }, (_, i) => i);
    const sumX = indices.reduce((sum, i) => sum + i, 0);
    const sumY = values.reduce((sum, val) => sum + val, 0);
    const sumXY = indices.reduce((sum, i) => sum + i * values[i], 0);
    const sumXX = indices.reduce((sum, i) => sum + i * i, 0);
    
    const slope = (n * sumXY - sumX * sumY) / (n * sumXX - sumX * sumX);
    
    return {
      mean: mean.toFixed(2),
      stdDev: stdDev.toFixed(2),
      trend: slope > 0.01 ? 'Increasing' : slope < -0.01 ? 'Decreasing' : 'Stable',
      trendValue: slope.toFixed(4),
      count: n
    };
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

  const plotData = createTimeSeriesData();
  const movingAvgTrace = createMovingAverageTrace();
  const trendStats = calculateTrendStats();

  return (
    <Card>
      <CardHeader
        title={
          <Box display="flex" alignItems="center" gap={1}>
            <TimelineIcon />
            <Typography variant="h6">Time Series Analysis</Typography>
          </Box>
        }
        subheader="Trend analysis and temporal patterns in experiment data"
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

        <Grid container spacing={3}>
          {/* Controls */}
          <Grid item xs={12}>
            <Box display="flex" gap={2} alignItems="center" flexWrap="wrap">
              <FormControl size="small" sx={{ minWidth: 150 }}>
                <InputLabel>Metric</InputLabel>
                <Select
                  value={selectedMetric}
                  label="Metric"
                  onChange={(e) => setSelectedMetric(e.target.value)}
                >
                  {metrics.map((metric) => (
                    <MenuItem key={metric.key} value={metric.key}>
                      {metric.label}
                    </MenuItem>
                  ))}
                </Select>
              </FormControl>

              <FormControl size="small" sx={{ minWidth: 120 }}>
                <InputLabel>Time Range</InputLabel>
                <Select
                  value={timeRange}
                  label="Time Range"
                  onChange={(e) => setTimeRange(e.target.value as any)}
                >
                  <MenuItem value="1h">Last Hour</MenuItem>
                  <MenuItem value="6h">Last 6 Hours</MenuItem>
                  <MenuItem value="24h">Last 24 Hours</MenuItem>
                  <MenuItem value="all">All Time</MenuItem>
                </Select>
              </FormControl>

              {trendStats && (
                <Box display="flex" gap={1}>
                  <Chip 
                    label={`Trend: ${trendStats.trend}`} 
                    color={trendStats.trend === 'Increasing' ? 'success' : 
                           trendStats.trend === 'Decreasing' ? 'error' : 'default'}
                    size="small"
                  />
                  <Chip 
                    label={`Count: ${trendStats.count}`} 
                    variant="outlined"
                    size="small"
                  />
                </Box>
              )}
            </Box>
          </Grid>

          {/* Main Chart */}
          <Grid item xs={12} lg={9}>
            {plotData.length === 0 ? (
              <Alert severity="info">
                No data available for the selected metric and time range.
              </Alert>
            ) : (
              <Box sx={{ height: 500 }}>
                <Plot
                  data={movingAvgTrace ? [...plotData, movingAvgTrace] : plotData}
                  layout={{
                    title: `${metrics.find(m => m.key === selectedMetric)?.label} Over Time`,
                    xaxis: { 
                      title: 'Time',
                      type: 'date',
                      gridcolor: '#e0e0e0'
                    },
                    yaxis: { 
                      title: metrics.find(m => m.key === selectedMetric)?.label,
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
            )}
          </Grid>

          {/* Statistics Panel */}
          <Grid item xs={12} lg={3}>
            <Card variant="outlined">
              <CardHeader
                title="Statistics"
                subheader="Current metric analysis"
              />
              <CardContent>
                {trendStats ? (
                  <Box>
                    <Typography variant="body2" gutterBottom>
                      <strong>Data Points:</strong> {trendStats.count}
                    </Typography>
                    <Typography variant="body2" gutterBottom>
                      <strong>Mean:</strong> {trendStats.mean}
                    </Typography>
                    <Typography variant="body2" gutterBottom>
                      <strong>Std Dev:</strong> {trendStats.stdDev}
                    </Typography>
                    <Typography variant="body2" gutterBottom>
                      <strong>Trend:</strong> {trendStats.trend}
                    </Typography>
                    <Typography variant="body2" color="text.secondary">
                      <strong>Slope:</strong> {trendStats.trendValue}
                    </Typography>
                  </Box>
                ) : (
                  <Typography variant="body2" color="text.secondary">
                    No statistics available
                  </Typography>
                )}
              </CardContent>
            </Card>
          </Grid>
        </Grid>
      </CardContent>
    </Card>
  );
};