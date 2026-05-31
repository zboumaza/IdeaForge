/**
 * API Client — Axios instance configured for the IdeaForge backend.
 *
 * WHAT THIS DOES:
 * 1. Points all requests to http://localhost:8000/api/v1/
 * 2. REQUEST INTERCEPTOR: Automatically attaches the JWT access token
 *    from localStorage to every outgoing request's Authorization header.
 * 3. RESPONSE INTERCEPTOR: When the server returns 401 (token expired),
 *    it automatically tries to refresh the token using the refresh token.
 *    If refresh succeeds → retries the original request.
 *    If refresh fails → logs the user out and redirects to /login.
 *
 * WHY INTERCEPTORS?
 * Without them, every single API call would need manual token-handling code.
 * Interceptors handle it in ONE place for the entire app.
 */

import axios, { AxiosError, InternalAxiosRequestConfig } from 'axios';
import type { ApiEnvelope, RefreshResponse } from '../types';

// ─── Create the Axios instance ───────────────────────────────
const apiClient = axios.create({
  baseURL: 'http://localhost:8000/api/v1/',
  headers: {
    'Content-Type': 'application/json',
  },
  timeout: 15000, // 15 second timeout
});

// ─── REQUEST INTERCEPTOR ─────────────────────────────────────
// Runs BEFORE every request is sent to the server.
// Attaches the JWT access token if one exists in localStorage.
apiClient.interceptors.request.use(
  (config: InternalAxiosRequestConfig) => {
    const token = localStorage.getItem('access_token');
    if (token && config.headers) {
      // The backend expects: Authorization: Bearer <token>
      config.headers.Authorization = `Bearer ${token}`;
    }
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

// ─── RESPONSE INTERCEPTOR ────────────────────────────────────
// Runs AFTER every response comes back from the server.
// If we get a 401, it means our access token expired.
// We try to get a new one using the refresh token.

// This flag prevents multiple simultaneous refresh attempts
let isRefreshing = false;
// Queue of requests that failed while we were refreshing
let failedQueue: Array<{
  resolve: (token: string) => void;
  reject: (error: any) => void;
}> = [];

/**
 * Process the queue of requests that were waiting for the token refresh.
 * If refresh succeeded, retry them all with the new token.
 * If refresh failed, reject them all.
 */
const processQueue = (error: any, token: string | null = null) => {
  failedQueue.forEach((promise) => {
    if (error) {
      promise.reject(error);
    } else {
      promise.resolve(token!);
    }
  });
  failedQueue = [];
};

apiClient.interceptors.response.use(
  // Success — just pass the response through
  (response) => response,

  // Error — check if it's a 401 and try to refresh
  async (error: AxiosError) => {
    const originalRequest = error.config as InternalAxiosRequestConfig & {
      _retry?: boolean;
    };

    // Only attempt refresh for 401 errors, and only once per request
    if (error.response?.status !== 401 || originalRequest._retry) {
      return Promise.reject(error);
    }

    // Don't try to refresh if we're already on the login/register/refresh endpoint
    const url = originalRequest.url || '';
    if (url.includes('auth/login') || url.includes('auth/register') || url.includes('auth/refresh')) {
      return Promise.reject(error);
    }

    // If another request is already refreshing, queue this one
    if (isRefreshing) {
      return new Promise((resolve, reject) => {
        failedQueue.push({ resolve, reject });
      }).then((token) => {
        if (originalRequest.headers) {
          originalRequest.headers.Authorization = `Bearer ${token}`;
        }
        return apiClient(originalRequest);
      });
    }

    // Mark that we're refreshing and that this request has been retried
    originalRequest._retry = true;
    isRefreshing = true;

    const refreshToken = localStorage.getItem('refresh_token');

    if (!refreshToken) {
      // No refresh token — user must log in again
      isRefreshing = false;
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
      return Promise.reject(error);
    }

    try {
      // Call the refresh endpoint to get a new access token
      const response = await axios.post<ApiEnvelope<RefreshResponse>>(
        'http://localhost:8000/api/v1/auth/refresh',
        { refresh: refreshToken }
      );

      const newAccessToken = response.data.data?.access;

      if (newAccessToken) {
        // Save the new token
        localStorage.setItem('access_token', newAccessToken);

        // Update the Authorization header for the original request
        if (originalRequest.headers) {
          originalRequest.headers.Authorization = `Bearer ${newAccessToken}`;
        }

        // Process any queued requests with the new token
        processQueue(null, newAccessToken);

        // Retry the original request
        return apiClient(originalRequest);
      }

      throw new Error('No access token in refresh response');
    } catch (refreshError) {
      // Refresh failed — clear everything and redirect to login
      processQueue(refreshError, null);
      localStorage.removeItem('access_token');
      localStorage.removeItem('refresh_token');
      localStorage.removeItem('user');
      window.location.href = '/login';
      return Promise.reject(refreshError);
    } finally {
      isRefreshing = false;
    }
  }
);

export default apiClient;
