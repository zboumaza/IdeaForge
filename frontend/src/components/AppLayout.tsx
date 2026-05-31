/**
 * AppLayout — Wraps authenticated pages with the Sidebar.
 *
 * This component is used inside PrivateRoute to show the sidebar
 * on all protected pages without repeating it in every page component.
 */

import React from 'react';
import Sidebar from './Sidebar';

interface AppLayoutProps {
  children: React.ReactNode;
}

const AppLayout: React.FC<AppLayoutProps> = ({ children }) => {
  return (
    <div className="app-layout">
      <Sidebar />
      <main className="app-main" style={{ marginLeft: '240px' }}>
        {children}
      </main>
    </div>
  );
};

export default AppLayout;
