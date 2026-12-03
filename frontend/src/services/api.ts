import axios, { AxiosError } from 'axios';
import type { ApiErrorResponse } from '../types';

const baseURL = import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1';

export const apiClient = axios.create({
  baseURL,
  withCredentials: true,
  headers: {
    'Content-Type': 'application/json',
  },
});

export function extractApiErrorMessage(error: unknown, fallback = 'Something went wrong. Please try again.'): string {
  if (axios.isAxiosError(error)) {
    const axiosErr = error as AxiosError<ApiErrorResponse>;
    if (axiosErr.response?.data?.message) {
      return axiosErr.response.data.message;
    }
    if (axiosErr.code === 'ERR_NETWORK') {
      return 'Unable to connect to the KnowBase AI server. Please check that the backend is running.';
    }
    if (axiosErr.response?.status === 401) {
      return 'Your session has expired. Please sign in again.';
    }
  }
  if (error instanceof Error && error.message) {
    return error.message;
  }
  return fallback;
}

apiClient.interceptors.response.use(
  (response) => response,
  (error: AxiosError<ApiErrorResponse>) => {
    if (error.response?.status === 401) {
      window.dispatchEvent(new CustomEvent('knowbase:unauthorized'));
    }
    return Promise.reject(error);
  },
);
