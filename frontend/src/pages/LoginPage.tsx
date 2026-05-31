/**
 * LoginPage — Where users sign in to IdeaForge.
 *
 * WHAT IT DOES:
 * 1. Shows a form with username + password fields
 * 2. On submit, calls AuthContext.login() which hits POST /api/v1/auth/login
 * 3. On success, redirects to the home page (or wherever the user was going)
 * 4. On error, shows the backend's error message
 *
 * IMPORTANT: The backend expects `username` (not email) for login.
 * This matches LoginSerializer which has username + password fields.
 */

import React, { useState, FormEvent } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../store/AuthContext';

const LoginPage: React.FC = () => {
  // Form state
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');

  // UI state
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Hooks
  const { login } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();

  // Where to redirect after login (defaults to home page)
  const from = (location.state as any)?.from?.pathname || '/';

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault(); // Prevent the browser from refreshing the page
    setError('');
    setIsSubmitting(true);

    try {
      await login(username, password);
      navigate(from, { replace: true }); // Redirect to intended page
    } catch (err: any) {
      // Show the error message from the backend
      if (err.response?.data?.errors) {
        const messages = err.response.data.errors.map((e: any) => e.message).join('. ');
        setError(messages);
      } else if (err.message) {
        setError(err.message);
      } else {
        setError('An unexpected error occurred. Please try again.');
      }
    } finally {
      setIsSubmitting(false);
    }
  };

  return (
    <div className="auth-page">
      {/* Background decoration */}
      <div className="auth-bg-shapes">
        <div className="auth-shape auth-shape-1" />
        <div className="auth-shape auth-shape-2" />
        <div className="auth-shape auth-shape-3" />
      </div>

      <div className="auth-container">
        {/* Left panel — branding */}
        <div className="auth-branding">
          <div className="auth-branding-content">
            <div className="auth-logo">
              <svg viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" className="auth-logo-icon">
                <path fillRule="evenodd" clipRule="evenodd" d="M20 0C20 11.0457 28.9543 20 40 20C28.9543 20 20 28.9543 20 40C20 28.9543 11.0457 20 0 20C11.0457 20 20 11.0457 20 0ZM20 13.5L26.5 20L20 26.5L13.5 20L20 13.5Z" fill="white"/>
              </svg>
              <h1 className="auth-logo-text">IdeaForge</h1>
            </div>
            <p className="auth-tagline">Where innovation takes shape.</p>
            <p className="auth-description">
              Collaborate with peers, build teams, and turn your ideas into
              reality. IdeaForge connects students, mentors, and institutions
              on a single platform.
            </p>
            <div className="auth-features">
              <div className="auth-feature">
                <span className="auth-feature-icon">💡</span>
                <span>Share &amp; refine ideas</span>
              </div>
              <div className="auth-feature">
                <span className="auth-feature-icon">👥</span>
                <span>Build diverse teams</span>
              </div>
              <div className="auth-feature">
                <span className="auth-feature-icon">📋</span>
                <span>Plan &amp; track progress</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right panel — login form */}
        <div className="auth-form-panel">
          <div className="auth-form-wrapper">
            <h2 className="auth-form-title">Welcome back</h2>
            <p className="auth-form-subtitle">Sign in to your account</p>

            {/* Error message */}
            {error && (
              <div className="auth-error" role="alert">
                <svg className="auth-error-icon" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="auth-form" id="login-form">
              <div className="form-group">
                <label htmlFor="login-username" className="form-label">Username</label>
                <input
                  id="login-username"
                  type="text"
                  className="form-input"
                  placeholder="Enter your username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                  autoComplete="username"
                  autoFocus
                />
              </div>

              <div className="form-group">
                <label htmlFor="login-password" className="form-label">Password</label>
                <input
                  id="login-password"
                  type="password"
                  className="form-input"
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  required
                  autoComplete="current-password"
                />
              </div>

              <button
                type="submit"
                className="btn btn-primary btn-full"
                disabled={isSubmitting}
                id="login-submit-button"
              >
                {isSubmitting ? (
                  <span className="btn-loading">
                    <span className="spinner spinner-sm" />
                    Signing in...
                  </span>
                ) : (
                  'Sign In'
                )}
              </button>
            </form>

            <p className="auth-switch">
              Don't have an account?{' '}
              <Link to="/register" className="auth-switch-link">Create one</Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default LoginPage;
