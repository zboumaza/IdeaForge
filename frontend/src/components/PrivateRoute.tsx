/**
 * PrivateRoute — Route guard that protects authenticated-only pages.
 *
 * HOW IT WORKS:
 * 1. It checks if the user is authenticated via AuthContext
 * 2. If still loading (checking localStorage) → shows a spinner
 * 3. If NOT authenticated → redirects to /login
 * 4. If authenticated → renders the child page
 *
 * USAGE IN App.tsx:
 *   <Route path="/" element={<PrivateRoute><IdeaFeedPage /></PrivateRoute>} />
 *
 * The <Navigate> component from react-router replaces the current URL
 * with /login. The `replace` prop means pressing "back" won't return
 * to the protected page (which would just redirect again).
 */

import React from 'react';
import { Navigate, useLocation } from 'react-router-dom';
import { useAuth } from '../store/AuthContext';

interface PrivateRouteProps {
  children: React.ReactNode;
}

const PrivateRoute: React.FC<PrivateRouteProps> = ({ children }) => {
  const { isAuthenticated, isLoading } = useAuth();
  const location = useLocation();

  // Still checking if the user is logged in — show a loading spinner
  if (isLoading) {
    return (
      <div className="page-loader">
        <div className="spinner" />
        <p>Loading...</p>
      </div>
    );
  }

  // Not authenticated — redirect to login
  // `state={{ from: location }}` saves where the user was trying to go,
  // so we can redirect them back after login
  if (!isAuthenticated) {
    return <Navigate to="/login" state={{ from: location }} replace />;
  }

  // Authenticated — render the protected page
  return <>{children}</>;
};

export default PrivateRoute;
