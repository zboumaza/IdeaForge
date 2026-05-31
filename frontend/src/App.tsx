/**
 * App.tsx — Root component with routing setup.
 *
 * ROUTING MAP:
 *   /login          → LoginPage        (public)
 *   /register       → RegisterPage     (public)
 *   /               → IdeaFeedPage     (protected — requires login)
 *   /ideas/:id      → IdeaDetailPage   (protected)
 *   /plans/:id      → PlanBoardPage    (protected)
 *   /teams/:id      → TeamDashboardPage(protected)
 *   /problems       → ProblemBoardPage (protected)
 *
 * HOW IT WORKS:
 * - <BrowserRouter> enables URL-based routing
 * - <AuthProvider> wraps everything so auth state is available everywhere
 * - <PrivateRoute> wraps protected pages — redirects to /login if not logged in
 * - <AppLayout> wraps protected pages with the Navbar
 */

import React from 'react';
import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider } from './store/AuthContext';
import PrivateRoute from './components/PrivateRoute';
import AppLayout from './components/AppLayout';

// Pages
import LoginPage from './pages/LoginPage';
import RegisterPage from './pages/RegisterPage';
import IdeaFeedPage from './pages/IdeaFeedPage';
import IdeaDetailPage from './pages/IdeaDetailPage';
import PlanBoardPage from './pages/PlanBoardPage';
import TeamDashboardPage from './pages/TeamDashboardPage';
import ProblemBoardPage from './pages/ProblemBoardPage';
import CreateIdeaPage from './pages/CreateIdeaPage';
import UserProfilePage from './pages/UserProfilePage';
import PlanListPage from './pages/PlanListPage';
import MyTeamsPage from './pages/MyTeamsPage';

// Styles
import './index.css';

function App() {
  return (
    <BrowserRouter>
      <AuthProvider>
        <Routes>
          {/* ─── Public routes (no login required) ─── */}
          <Route path="/login" element={<LoginPage />} />
          <Route path="/register" element={<RegisterPage />} />

          {/* ─── Protected routes (login required) ─── */}
          <Route
            path="/"
            element={
              <PrivateRoute>
                <AppLayout>
                  <IdeaFeedPage />
                </AppLayout>
              </PrivateRoute>
            }
          />
          <Route
            path="/ideas/:id"
            element={
              <PrivateRoute>
                <AppLayout>
                  <IdeaDetailPage />
                </AppLayout>
              </PrivateRoute>
            }
          />
          <Route
            path="/plans/:id"
            element={
              <PrivateRoute>
                <AppLayout>
                  <PlanBoardPage />
                </AppLayout>
              </PrivateRoute>
            }
          />
          <Route
            path="/teams/:id"
            element={
              <PrivateRoute>
                <AppLayout>
                  <TeamDashboardPage />
                </AppLayout>
              </PrivateRoute>
            }
          />
          <Route
            path="/problems"
            element={
              <PrivateRoute>
                <AppLayout>
                  <ProblemBoardPage />
                </AppLayout>
              </PrivateRoute>
            }
          />

          <Route
            path="/ideas/new"
            element={
              <PrivateRoute>
                <AppLayout>
                  <CreateIdeaPage />
                </AppLayout>
              </PrivateRoute>
            }
          />
          <Route
            path="/plans"
            element={
              <PrivateRoute>
                <AppLayout>
                  <PlanListPage />
                </AppLayout>
              </PrivateRoute>
            }
          />
          <Route
            path="/my-teams"
            element={
              <PrivateRoute>
                <AppLayout>
                  <MyTeamsPage />
                </AppLayout>
              </PrivateRoute>
            }
          />
          <Route
            path="/profile"
            element={
              <PrivateRoute>
                <AppLayout>
                  <UserProfilePage />
                </AppLayout>
              </PrivateRoute>
            }
          />

          {/* ─── Catch-all: redirect unknown routes to home ─── */}
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </AuthProvider>
    </BrowserRouter>
  );
}

export default App;
