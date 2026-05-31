import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../api/client';

interface PlanList {
  id: string;
  title: string;
  status: string;
  idea_title: string;
  progress: number;
}

const PlanListPage: React.FC = () => {
  const navigate = useNavigate();
  const [plans, setPlans] = useState<PlanList[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchPlans = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get('plans');
      if (res.data.status === 'success') {
        setPlans(res.data.data);
      }
    } catch {
      setError('Failed to load plans.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchPlans();
  }, [fetchPlans]);

  if (loading) {
    return <div className="feed-loading"><div className="spinner" /><p>Loading plans...</p></div>;
  }

  if (error) {
    return (
      <div className="page-container">
        <div className="auth-error" style={{ maxWidth: 500 }}><span>{error}</span></div>
      </div>
    );
  }

  return (
    <div className="page-container" style={{ maxWidth: 'none' }}>
      <div className="plan-header">
        <div>
          <h1 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>
            Plans
          </h1>
          <p className="page-subtitle">View all available plans</p>
        </div>
      </div>

      <div className="grid">
        {plans.length === 0 ? (
          <div className="empty-state" style={{ gridColumn: '1 / -1' }}>
            <div className="empty-state-icon">
              <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>
            </div>
            <p className="empty-state-title">No plans yet</p>
            <p className="empty-state-text">There are currently no active plans in the system.</p>
          </div>
        ) : (
          plans.map((plan) => (
            <div 
              key={plan.id} 
              className="card" 
              onClick={() => navigate(`/plans/${plan.id}`)}
              style={{ cursor: 'pointer' }}
            >
              <div className="card-header">
                <h3>{plan.title}</h3>
                <span className={`badge ${
                  plan.status === 'Active' ? 'badge-success' : 'badge-neutral'
                }`}>{plan.status}</span>
              </div>
              <p style={{ color: 'var(--text-secondary)', marginBottom: '1rem' }}>
                Idea: {plan.idea_title}
              </p>
              
              <div className="plan-progress">
                <div className="plan-progress-header" style={{ marginBottom: '0.25rem', fontSize: '0.8rem' }}>
                  <span>Progress</span>
                  <span>{plan.progress}%</span>
                </div>
                <div className="plan-progress-bar" style={{ height: '6px' }}>
                  <div
                    className="plan-progress-fill"
                    style={{ width: `${plan.progress}%` }}
                  />
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default PlanListPage;
