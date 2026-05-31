import React from 'react';
import { Link, useLocation, useNavigate } from 'react-router-dom';
import { useAuth } from '../store/AuthContext';

const Sidebar: React.FC = () => {
  const { user, logout } = useAuth();
  const location = useLocation();
  const navigate = useNavigate();

  const handleLogout = async () => {
    await logout();
    navigate('/login');
  };

  // Helper to check if a nav link is active
  const isActive = (path: string) => {
    if (path === '/') {
      return location.pathname === '/';
    }
    return location.pathname.startsWith(path);
  };

  // Get user initials for the avatar circle
  const initials = user?.username?.slice(0, 2).toUpperCase() || '??';

  return (
    <aside className="sidebar" id="main-sidebar">
      {/* Brand / Logo */}
      <Link to="/" className="sidebar-brand">
        <div className="sidebar-brand-icon">
          <svg viewBox="0 0 40 40" fill="none" xmlns="http://www.w3.org/2000/svg" width="24" height="24">
            <path fillRule="evenodd" clipRule="evenodd" d="M20 0C20 11.0457 28.9543 20 40 20C28.9543 20 20 28.9543 20 40C20 28.9543 11.0457 20 0 20C11.0457 20 20 11.0457 20 0ZM20 13.5L26.5 20L20 26.5L13.5 20L20 13.5Z" fill="white"/>
          </svg>
        </div>
        <span className="sidebar-brand-text">IdeaForge</span>
      </Link>

      {/* Navigation links */}
      <ul className="sidebar-nav">
        <li>
          <Link
            to="/"
            className={`sidebar-link ${isActive('/') ? 'active' : ''}`}
            id="nav-ideas"
          >
            <span className="sidebar-icon">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M9 18h6"/><path d="M10 22h4"/><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1.45.62 2.84 1.5 3.5.76.76 1.23 1.52 1.41 2.5"/></svg>
            </span> Ideas
          </Link>
        </li>
        <li>
          <Link
            to="/ideas/new"
            className={`sidebar-link ${isActive('/ideas/new') ? 'active' : ''}`}
            id="nav-new-idea"
          >
            <span className="sidebar-icon">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><path d="M8 12h8"/><path d="M12 8v8"/></svg>
            </span> Create Idea
          </Link>
        </li>
        <li>
          <Link
            to="/problems"
            className={`sidebar-link ${isActive('/problems') ? 'active' : ''}`}
            id="nav-problems"
          >
            <span className="sidebar-icon">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m8 2 1.88 1.88"/><path d="M14.12 3.88 16 2"/><path d="M9 7.13v-1a3.003 3.003 0 1 1 6 0v1"/><path d="M12 20c-3.3 0-6-2.7-6-6v-3a4 4 0 0 1 4-4h4a4 4 0 0 1 4 4v3c0 3.3-2.7 6-6 6"/><path d="M12 20v-9"/><path d="M6.53 9C4.6 8.8 3 7.1 3 5"/><path d="M6 13H2"/><path d="M3 21c0-2.1 1.7-3.9 3.8-4"/><path d="M20.97 5c0 2.1-1.6 3.8-3.5 4"/><path d="M22 13h-4"/><path d="M17.2 17c2.1.1 3.8 1.9 3.8 4"/></svg>
            </span> Problems
          </Link>
        </li>
        <li>
          <Link
            to="/plans"
            className={`sidebar-link ${isActive('/plans') ? 'active' : ''}`}
            id="nav-plans"
          >
            <span className="sidebar-icon">
              <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>
            </span> Plans
          </Link>
        </li>
        <li>
          <Link
            to="/my-teams"
            className={`sidebar-link ${isActive('/my-teams') ? 'active' : ''}`}
            id="nav-teams"
          >
            <span className="sidebar-icon">👥</span> My Teams
          </Link>
        </li>
        {/* Admin-only link (RBAC) */}
        {user?.is_admin && (
          <li>
            <Link
              to="/admin"
              className={`sidebar-link ${isActive('/admin') ? 'active' : ''}`}
              id="nav-admin"
            >
              <span className="sidebar-icon">
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/><circle cx="12" cy="12" r="3"/></svg>
              </span> Admin Console
            </Link>
          </li>
        )}
      </ul>

      {/* User info + logout at the bottom */}
      <div className="sidebar-footer">
        <div 
          className="sidebar-user" 
          onClick={() => navigate('/profile')}
          style={{ cursor: 'pointer' }}
        >
          <div 
            className="sidebar-avatar" 
            title={user?.username || ''} 
          >
            {initials}
          </div>
          <span className="sidebar-username">{user?.username}</span>
        </div>
        <button
          className="sidebar-logout"
          onClick={handleLogout}
        >
          Logout
        </button>
      </div>
    </aside>
  );
};

export default Sidebar;
