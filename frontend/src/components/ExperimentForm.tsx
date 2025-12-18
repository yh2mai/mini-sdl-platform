import React, { useState } from 'react';
import {
  Card,
  CardContent,
  CardHeader,
  TextField,
  Button,
  Box,
  Alert,
  CircularProgress,
  Typography,
  FormControl,
  InputLabel,
  Select,
  MenuItem
} from '@mui/material';
import { experimentApi } from '../services/api';
import { CreateExperimentRequest, Experiment } from '../types/experiment';

interface ExperimentFormProps {
  onExperimentCreated?: (experiment: Experiment) => void;
}

export const ExperimentForm: React.FC<ExperimentFormProps> = ({ onExperimentCreated }) => {
  const [formData, setFormData] = useState<CreateExperimentRequest>({
    experiment_type: 'simulation',
    parameters: {
      k: 0
    }
  });
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [success, setSuccess] = useState<string | null>(null);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setSuccess(null);

    try {
      // Validate k parameter
      if (typeof formData.parameters.k !== 'number' || isNaN(formData.parameters.k)) {
        throw new Error('Parameter k must be a valid number');
      }

      const experiment = await experimentApi.createExperiment(formData);
      setSuccess(`Experiment created successfully! ID: ${experiment.id}`);
      
      // Reset form
      setFormData({
        experiment_type: 'simulation',
        parameters: { k: 0 }
      });

      if (onExperimentCreated) {
        onExperimentCreated(experiment);
      }
    } catch (err: any) {
      setError(err.response?.data?.detail || err.message || 'Failed to create experiment');
    } finally {
      setLoading(false);
    }
  };

  const handleKChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = parseFloat(e.target.value);
    setFormData(prev => ({
      ...prev,
      parameters: {
        ...prev.parameters,
        k: isNaN(value) ? 0 : value
      }
    }));
  };

  return (
    <Card>
      <CardHeader 
        title="Create New Experiment"
        subheader="Submit a new experiment with parameter k. Result will be calculated as 3k + 6"
      />
      <CardContent>
        <Box component="form" onSubmit={handleSubmit} sx={{ display: 'flex', flexDirection: 'column', gap: 2 }}>
          <FormControl fullWidth>
            <InputLabel>Experiment Type</InputLabel>
            <Select
              value={formData.experiment_type}
              label="Experiment Type"
              onChange={(e) => setFormData(prev => ({ ...prev, experiment_type: e.target.value }))}
            >
              <MenuItem value="simulation">Simulation</MenuItem>
              <MenuItem value="optimization">Optimization</MenuItem>
            </Select>
          </FormControl>

          <TextField
            label="Parameter k"
            type="number"
            value={formData.parameters.k}
            onChange={handleKChange}
            required
            fullWidth
            helperText="Enter a numeric value for parameter k"
            inputProps={{
              step: "any"
            }}
          />

          <Typography variant="body2" color="text.secondary">
            Expected result: {3 * formData.parameters.k + 6}
          </Typography>

          {error && (
            <Alert severity="error">{error}</Alert>
          )}

          {success && (
            <Alert severity="success">{success}</Alert>
          )}

          <Button
            type="submit"
            variant="contained"
            disabled={loading}
            startIcon={loading ? <CircularProgress size={20} /> : null}
          >
            {loading ? 'Creating...' : 'Create Experiment'}
          </Button>
        </Box>
      </CardContent>
    </Card>
  );
};