/**
 * AuthContext — Global authentication state for the entire app.
 *
 * WHAT IS CONTEXT?
 * React Context lets you share data across components without passing props
 * through every level. Think of it as a "global variable" for React.
 *
 * WHAT THIS STORES:
 * - user: The logged-in user object (or null if not logged in)
 * - accessToken: The JWT access token
 * - isAuthenticated: Quick boolean check
 * - isLoading: True while we're checking if the user is already logged in
 *
 * WHAT THIS PROVIDES:
 * - login(username, password): Sends credentials to the backend, stores tokens
 * - register(data): Creates a new account
 * - logout(): Clears tokens and user data
 *
 * HOW TOKEN PERSISTENCE WORKS:
 * When the user logs in, we store their tokens and user data in localStorage.
 * When the app loads, we check localStorage to restore the session.
 * This way the user stays logged in even after refreshing the page.
 */

import React, { createContext, useContext, useState, useEffect, useCallback, ReactNode } from 'react';
import apiClient from '../api/client';
import type { User, LoginResponse, RegisterPayload, ApiEnvelope } from '../types';

// ─── Define the shape of the context ─────────────────────────
interface AuthContextType {
  user: User | null;
  accessToken: string | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  login: (username: string, password: string) => Promise<void>;
  register: (data: RegisterPayload) => Promise<void>;
  logout: () => Promise<void>;
  updateUser: (user: User) => void;
}

// Create the context with undefined default (we'll provide real values via Provider)
const AuthContext = createContext<AuthContextType | undefined>(undefined);

// ─── Provider Component ──────────────────────────────────────
// Wrap your app in <AuthProvider> to give all children access to auth state.

interface AuthProviderProps {
  children: ReactNode;
}

export const AuthProvider: React.FC<AuthProviderProps> = ({ children }) => {
  const [user, setUser] = useState<User | null>(null);
  const [accessToken, setAccessToken] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(true); // Start as true — we need to check localStorage

  // Computed property — are we logged in?
  const isAuthenticated = !!user && !!accessToken;

  // ─── On app load: restore session from localStorage ──────
  useEffect(() => {
    const storedToken = localStorage.getItem('access_token');
    const storedUser = localStorage.getItem('user');

    if (storedToken && storedUser) {
      try {
        setAccessToken(storedToken);
        setUser(JSON.parse(storedUser));
      } catch {
        // Corrupted data — clear it
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        localStorage.removeItem('user');
      }
    }

    setIsLoading(false); // Done checking — now the app can render
  }, []);

  // ─── Login ───────────────────────────────────────────────
  const login = useCallback(async (username: string, password: string) => {
    // POST to /api/v1/auth/login with username + password
    const response = await apiClient.post<ApiEnvelope<LoginResponse>>('auth/login', {
      username,
      password,
    });

    const data = response.data;

    if (data.status === 'error' || !data.data) {
      // Build a readable error message from the backend's error array
      const errorMsg = data.errors?.map((e) => e.message).join(', ') || 'Login failed';
      throw new Error(errorMsg);
    }

    const { access, refresh, user: userData } = data.data;

    // Save to localStorage (survives page refresh)
    localStorage.setItem('access_token', access);
    localStorage.setItem('refresh_token', refresh);
    localStorage.setItem('user', JSON.stringify(userData));

    // Update React state (triggers re-render throughout the app)
    setAccessToken(access);
    setUser(userData);
  }, []);

  // ─── Register ────────────────────────────────────────────
  const register = useCallback(async (payload: RegisterPayload) => {
    // POST to /api/v1/auth/register
    const response = await apiClient.post<ApiEnvelope<User>>('auth/register', payload);

    const data = response.data;

    if (data.status === 'error' || !data.data) {
      const errorMsg = data.errors?.map((e) => e.message).join(', ') || 'Registration failed';
      throw new Error(errorMsg);
    }

    // Registration successful — but user still needs to log in
    // (We don't auto-login because the backend doesn't return tokens on register)
  }, []);

  // ─── Logout ──────────────────────────────────────────────
  const logout = useCallback(async () => {
    const refreshToken = localStorage.getItem('refresh_token');

    try {
      // Tell the backend to blacklist the refresh token
      if (refreshToken) {
        await apiClient.post('auth/logout', { refresh: refreshToken });
      }
    } catch {
      // Even if the API call fails, we still want to clear local state
    }

    // Clear everything
    localStorage.removeItem('access_token');
    localStorage.removeItem('refresh_token');
    localStorage.removeItem('user');
    setAccessToken(null);
    setUser(null);
  }, []);

  // ─── Update User (for profile edits) ────────────────────
  const updateUser = useCallback((updatedUser: User) => {
    setUser(updatedUser);
    localStorage.setItem('user', JSON.stringify(updatedUser));
  }, []);

  // ─── Provide the context to children ────────────────────
  return (
    <AuthContext.Provider
      value={{
        user,
        accessToken,
        isAuthenticated,
        isLoading,
        login,
        register,
        logout,
        updateUser,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

// ─── Custom Hook ─────────────────────────────────────────────
// Instead of useContext(AuthContext) everywhere, use useAuth().
// This also gives a helpful error if used outside <AuthProvider>.

export const useAuth = (): AuthContextType => {
  const context = useContext(AuthContext);
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider');
  }
  return context;
};
