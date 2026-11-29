import axios from 'axios';
import { getVoterToken } from './voterToken';

const BASE_URL = import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:5000';

const client = axios.create({
  baseURL: BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 10000,
});

// Automatically inject anonymous voter token header
client.interceptors.request.use((config) => {
  const token = getVoterToken();
  if (token) {
    config.headers['X-Voter-Token'] = token;
  }
  return config;
});

// Centralized error handler helper
const handleApiError = (error) => {
  if (error.response && error.response.data && error.response.data.error) {
    throw new Error(error.response.data.error);
  }
  if (error.code === 'ECONNABORTED' || (error.message && error.message.includes('Network Error'))) {
    throw new Error('Unable to connect to FixUp backend. Please verify the Flask server is running.');
  }
  throw error;
};

export const api = {
  /**
   * Health check to verify backend connectivity and ML model loading
   */
  async checkHealth() {
    try {
      const response = await client.get('/api/health');
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Fetch real-time dashboard summary metrics from SQLite
   */
  async getDashboardSummary() {
    try {
      const response = await client.get('/api/dashboard/summary');
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Check complaint text clarity and completeness before submission
   */
  async checkClarity(complaintText) {
    try {
      const response = await client.post('/api/complaints/check-clarity', {
        complaint_text: complaintText,
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Check for potential duplicate or similar complaints using TF-IDF cosine similarity
   */
  async checkDuplicates(complaintText, threshold = 0.35, excludeComplaintId = null) {
    try {
      const response = await client.post('/api/complaints/check-duplicates', {
        complaint_text: complaintText,
        threshold: threshold,
        exclude_complaint_id: excludeComplaintId,
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Submit a new complaint (triggers preprocessing and ML prediction)
   */
  async submitComplaint(complaintText) {
    try {
      const response = await client.post('/api/complaints', {
        complaint_text: complaintText,
      });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Track complaint details and complete status history by tracking ID
   */
  async trackComplaint(complaintId) {
    try {
      const trimmedId = encodeURIComponent(complaintId.trim());
      const response = await client.get(`/api/complaints/${trimmedId}`);
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Fetch public complaint history list
   */
  async getComplaintHistory() {
    try {
      const response = await client.get('/api/complaints');
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Fetch community complaints with Smart Priority Ranking and vote counts
   */
  async getCommunityComplaints(params = {}) {
    try {
      const response = await client.get('/api/community/complaints', { params });
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Upvote a complaint anonymously
   */
  async voteComplaint(complaintId) {
    try {
      const response = await client.post(`/api/community/complaints/${encodeURIComponent(complaintId)}/vote`);
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },

  /**
   * Remove an upvote
   */
  async unvoteComplaint(complaintId) {
    try {
      const response = await client.delete(`/api/community/complaints/${encodeURIComponent(complaintId)}/vote`);
      return response.data;
    } catch (error) {
      return handleApiError(error);
    }
  },
};

export default api;
