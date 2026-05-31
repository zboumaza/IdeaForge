/**
 * Navbar — Top navigation bar shown on all authenticated pages.
 *
 * Shows: Logo, nav links, user avatar, and logout button.
 * RBAC: Only shows "Admin" link if user.is_admin is true.
 */

import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../store/AuthContext';

const Navbar: React.FC = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  // Helper to check if a nav link is active
  const isActive = (path: string) =>
    location.pathname === path || location.pathname.startsWith(path + '/');

  // Get user initials for the avatar circle
  const initials = user?.username?.slice(0, 2).toUpperCase() || '??';

  return (
    <nav className="navbar" id="main-navbar">
      {/* Brand / Logo */}
      <Link to="/" className="navbar-brand">
        <svg viewBox="0 0 32 32" fill="none" className="navbar-brand-icon">
          <rect width="32" height="32" rx="8" fill="url(#nav-logo-grad)" />
          <path d="M10 23V9h5.2c1.2 0 2.2.3 2.9 1 .7.7 1.1 1.6 1.1 2.7 0 .8-.2 1.5-.6 2.1-.4.6-1 1-1.7 1.2L19.6 23h-2.5l-2.4-5.4H12.5V23H10zm2.5-7.4h2.6c.7 0 1.2-.2 1.5-.5.4-.4.5-.8.5-1.4 0-.6-.2-1-.5-1.4-.3-.4-.8-.5-1.5-.5h-2.6v3.8z" fill="white"/>
          <defs>
            <linearGradient id="nav-logo-grad" x1="0" y1="0" x2="32" y2="32">
              <stop stopColor="#6366f1" />
              <stop offset="1" stopColor="#8b5cf6" />
            </linearGradient>
          </defs>
        </svg>
        <span className="navbar-brand-text">IdeaForge</span>
      </Link>

      {/* Navigation links */}
      <ul className="navbar-nav">
        <li>
          <Link
            to="/"
            className={`navbar-link ${isActive('/') && location.pathname === '/' ? 'active' : ''}`}
            id="nav-ideas"
            style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M9 18h6"/><path d="M10 22h4"/><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1.45.62 2.84 1.5 3.5.76.76 1.23 1.52 1.41 2.5"/></svg>
            Ideas
          </Link>
        </li>
        <li>
          <Link
            to="/ideas/new"
            className={`navbar-link ${isActive('/ideas/new') ? 'active' : ''}`}
            id="nav-new-idea"
            style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><path d="M8 12h8"/><path d="M12 8v8"/></svg>
            New Idea
          </Link>
        </li>
        <li>
          <Link
            to="/plans"
            className={`navbar-link ${isActive('/plans') ? 'active' : ''}`}
            id="nav-plans"
            style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>
            Plans
          </Link>
        </li>
        <li>
          <Link
            to="/problems"
            className={`navbar-link ${isActive('/problems') ? 'active' : ''}`}
            id="nav-problems"
            style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}
          >
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11v6"/><path d="M12 17h.01"/></svg>
            Problems
          </Link>
        </li>
        {/* Admin-only link (RBAC) */}
        {user?.is_admin && (
          <li>
            <Link
              to="/admin"
              className={`navbar-link ${isActive('/admin') ? 'active' : ''}`}
              id="nav-admin"
              style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}
            >
              <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/></svg>
              Admin Console
            </Link>
          </li>
        )}
      </ul>

      {/* Right side: user info + logout */}
      <div className="navbar-actions">
        <Link to="/profile" style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', textDecoration: 'none' }}>
          {user?.username}
        </Link>
        <div 
          className="navbar-avatar" 
          title={user?.username || ''} 
          id="navbar-user-avatar"
          onClick={() => navigate('/profile')}
          style={{ cursor: 'pointer' }}
        >
          {initials}
        </div>
        <button
          className="btn btn-ghost btn-sm"
          onClick={handleLogout}
          id="navbar-logout-button"
        >
          Logout
        </button>
      </div>
    </nav>
  );
};

export default Navbar;
