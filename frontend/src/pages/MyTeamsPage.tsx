import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../api/client';

interface Team {
  id: string;
  name: string;
  idea_title: string;
  active_member_count: number;
  is_open: boolean;
}

const MyTeamsPage: React.FC = () => {
  const navigate = useNavigate();
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const fetchTeams = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get('users/teams');
      if (res.data.status === 'success') {
        setTeams(res.data.data);
      }
    } catch {
      setError('Failed to load your teams.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchTeams();
  }, [fetchTeams]);

  if (loading) {
    return <div className="feed-loading"><div className="spinner" /><p>Loading your teams...</p></div>;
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
      <div className="feed-header" style={{
        marginBottom: '2rem',
        padding: '1.5rem',
        background: 'linear-gradient(to right, var(--surface-color), transparent)',
        borderRadius: 'var(--radius-lg)',
        borderLeft: '4px solid var(--primary)',
        display: 'flex',
        alignItems: 'center',
        gap: '1.5rem'
      }}>
        <div style={{
          width: '56px',
          height: '56px',
          borderRadius: '12px',
          background: 'rgba(59, 130, 246, 0.1)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: 'var(--primary)',
          flexShrink: 0,
          fontSize: '1.5rem'
        }}>
          👥
        </div>
        <div>
          <h1 className="page-title" style={{ marginBottom: '0.25rem', fontSize: '1.75rem', fontWeight: 700, letterSpacing: '-0.02em' }}>
            My Teams
          </h1>
          <p className="page-subtitle" style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '1rem' }}>
            Projects and teams you have joined
          </p>
        </div>
      </div>

      <div className="grid">
        {teams.length === 0 ? (
          <div className="empty-state" style={{ gridColumn: '1 / -1' }}>
            <div className="empty-state-icon">👥</div>
            <p className="empty-state-title">No teams yet</p>
            <p className="empty-state-text">You haven't joined any teams. Explore ideas and request to join a team!</p>
            <button 
              className="btn btn-primary" 
              style={{ marginTop: '1rem' }}
              onClick={() => navigate('/')}
            >
              Browse Ideas
            </button>
          </div>
        ) : (
          teams.map((team) => (
            <div 
              key={team.id} 
              className="card" 
              onClick={() => navigate(`/teams/${team.id}`)}
              style={{ cursor: 'pointer', transition: 'transform 0.2s', ':hover': { transform: 'translateY(-2px)' } } as React.CSSProperties}
            >
              <div className="card-header">
                <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', margin: 0 }}>
                  👥 {team.name}
                </h3>
              </div>
              <p style={{ color: 'var(--text-secondary)', marginBottom: '1.5rem', marginTop: '0.5rem' }}>
                Project: <span style={{ fontWeight: 500, color: 'var(--text-color)' }}>{team.idea_title}</span>
              </p>
              
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', borderTop: '1px solid var(--border-color)', paddingTop: '1rem' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-secondary)', fontSize: '0.9rem' }}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
                  {team.active_member_count} Members
                </div>
                <div>
                  {team.is_open ? (
                    <span className="badge badge-success" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                      <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} /> Open
                    </span>
                  ) : (
                    <span className="badge badge-danger" style={{ display: 'flex', alignItems: 'center', gap: '0.25rem' }}>
                      <span style={{ width: 6, height: 6, borderRadius: '50%', background: 'currentColor' }} /> Closed
                    </span>
                  )}
                </div>
              </div>
            </div>
          ))
        )}
      </div>
    </div>
  );
};

export default MyTeamsPage;
