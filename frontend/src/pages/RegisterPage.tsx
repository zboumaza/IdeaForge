/**
 * RegisterPage — Where new users create an account.
 *
 * WHAT IT DOES:
 * 1. Shows a form with username, email, password, and confirm password fields
 * 2. On submit, calls AuthContext.register() → POST /api/v1/auth/register
 * 3. On success, redirects to the login page with a success message
 * 4. On error, shows the backend's validation errors
 *
 * IMPORTANT: After registration, the user must log in separately.
 * The backend doesn't return tokens on registration (by design).
 */

import React, { useState, FormEvent } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { useAuth } from '../store/AuthContext';

const RegisterPage: React.FC = () => {
  // Form state
  const [username, setUsername] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [passwordConfirm, setPasswordConfirm] = useState('');
  const [bio, setBio] = useState('');

  // UI state
  const [error, setError] = useState('');
  const [isSubmitting, setIsSubmitting] = useState(false);

  // Hooks
  const { register } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e: FormEvent) => {
    e.preventDefault();
    setError('');

    // Client-side validation — check before hitting the server
    if (password !== passwordConfirm) {
      setError('Passwords do not match.');
      return;
    }

    if (password.length < 8) {
      setError('Password must be at least 8 characters.');
      return;
    }

    setIsSubmitting(true);

    try {
      await register({
        username,
        email,
        password,
        password_confirm: passwordConfirm,
        bio: bio || undefined,
      });

      // Success — go to login page
      navigate('/login', {
        state: { message: 'Account created successfully! Please sign in.' },
      });
    } catch (err: any) {
      if (err.response?.data?.errors) {
        const messages = err.response.data.errors.map((e: any) => `${e.field}: ${e.message}`).join('. ');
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
            <p className="auth-tagline">Join the community.</p>
            <p className="auth-description">
              Create your account to start sharing ideas, joining teams,
              and building innovative projects with students from your institution.
            </p>
            <div className="auth-features">
              <div className="auth-feature">
                <span className="auth-feature-icon">🚀</span>
                <span>Launch your ideas</span>
              </div>
              <div className="auth-feature">
                <span className="auth-feature-icon">🎯</span>
                <span>Find the right team</span>
              </div>
              <div className="auth-feature">
                <span className="auth-feature-icon">📈</span>
                <span>Track your impact</span>
              </div>
            </div>
          </div>
        </div>

        {/* Right panel — registration form */}
        <div className="auth-form-panel">
          <div className="auth-form-wrapper">
            <h2 className="auth-form-title">Create account</h2>
            <p className="auth-form-subtitle">Fill in your details to get started</p>

            {/* Error message */}
            {error && (
              <div className="auth-error" role="alert">
                <svg className="auth-error-icon" viewBox="0 0 20 20" fill="currentColor">
                  <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z" clipRule="evenodd" />
                </svg>
                <span>{error}</span>
              </div>
            )}

            <form onSubmit={handleSubmit} className="auth-form" id="register-form">
              <div className="form-group">
                <label htmlFor="register-username" className="form-label">Username</label>
                <input
                  id="register-username"
                  type="text"
                  className="form-input"
                  placeholder="Choose a username"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  required
                  maxLength={50}
                  autoFocus
                />
              </div>

              <div className="form-group">
                <label htmlFor="register-email" className="form-label">Email</label>
                <input
                  id="register-email"
                  type="email"
                  className="form-input"
                  placeholder="your.email@university.edu"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  required
                />
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="register-password" className="form-label">Password</label>
                  <input
                    id="register-password"
                    type="password"
                    className="form-input"
                    placeholder="Min 8 characters"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    required
                    minLength={8}
                    autoComplete="new-password"
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="register-password-confirm" className="form-label">Confirm Password</label>
                  <input
                    id="register-password-confirm"
                    type="password"
                    className="form-input"
                    placeholder="Re-enter password"
                    value={passwordConfirm}
                    onChange={(e) => setPasswordConfirm(e.target.value)}
                    required
                    minLength={8}
                    autoComplete="new-password"
                  />
                </div>
              </div>

              <div className="form-group">
                <label htmlFor="register-bio" className="form-label">
                  Bio <span className="form-label-optional">(optional)</span>
                </label>
                <textarea
                  id="register-bio"
                  className="form-input form-textarea"
                  placeholder="Tell us about yourself..."
                  value={bio}
                  onChange={(e) => setBio(e.target.value)}
                  rows={3}
                />
              </div>

              <button
                type="submit"
                className="btn btn-primary btn-full"
                disabled={isSubmitting}
                id="register-submit-button"
              >
                {isSubmitting ? (
                  <span className="btn-loading">
                    <span className="spinner spinner-sm" />
                    Creating account...
                  </span>
                ) : (
                  'Create Account'
                )}
              </button>
            </form>

            <p className="auth-switch">
              Already have an account?{' '}
              <Link to="/login" className="auth-switch-link">Sign in</Link>
            </p>
          </div>
        </div>
      </div>
    </div>
  );
};

export default RegisterPage;
