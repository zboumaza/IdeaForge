/**
 * TeamDashboardPage — Team management dashboard.
 *
 * FEATURES:
 * - Team info header (name, description, idea link)
 * - Members table with role badges
 * - Pending join requests (Leader only) with approve/reject
 * - Skill gap report (required vs present vs missing)
 * - Quick actions: open/close team, remove member (Leader)
 *
 * API CALLS:
 * - GET   /api/v1/teams/{id}                    → team detail
 * - GET   /api/v1/teams/{id}/skill-gap          → skill gap report
 * - PATCH /api/v1/join-requests/{id}            → approve/reject
 * - DELETE /api/v1/teams/{id}/members/{user_id} → remove member
 */

import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import apiClient from '../api/client';
import { useAuth } from '../store/AuthContext';

interface SkillItem { id: string; name: string; domain: string; }
interface MemberItem {
  id: string;
  user: { id: string; username: string; email: string; bio: string | null; role: string; skills: SkillItem[] };
  role: string; status: string; joined_at: string;
}
interface JoinRequestItem {
  id: string; team: string; team_name: string;
  user: { id: string; username: string; email: string; bio: string | null; role: string; skills: SkillItem[] };
  message: string; status: string; requested_at: string;
}
interface TeamDetail {
  id: string; name: string; description: string; is_open: boolean;
  idea_id: string; idea_title: string;
  required_skills: SkillItem[]; active_member_count: number;
  members: MemberItem[]; pending_requests: JoinRequestItem[];
  created_at: string;
}
interface SkillGap {
  required: SkillItem[]; present: SkillItem[]; missing: SkillItem[];
}

const ROLE_CLASS: Record<string, string> = {
  Leader: 'badge-primary', Member: 'badge-neutral',
};

const TeamDashboardPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [team, setTeam] = useState<TeamDetail | null>(null);
  const [skillGap, setSkillGap] = useState<SkillGap | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionLoading, setActionLoading] = useState('');

  const fetchTeam = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get(`teams/${id}`);
      if (res.data.status === 'success') setTeam(res.data.data);
    } catch { setError('Failed to load team.'); }
    finally { setLoading(false); }
  }, [id]);

  const fetchSkillGap = useCallback(async () => {
    try {
      const res = await apiClient.get(`teams/${id}/skill-gap`);
      if (res.data.status === 'success') setSkillGap(res.data.data);
    } catch { /* silent */ }
  }, [id]);

  useEffect(() => { fetchTeam(); fetchSkillGap(); }, [fetchTeam, fetchSkillGap]);

  // Approve/Reject join request
  const handleJoinAction = async (requestId: string, action: 'approve' | 'reject') => {
    setActionLoading(requestId);
    try {
      await apiClient.patch(`join-requests/${requestId}`, { action });
      await fetchTeam();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed');
    } finally { setActionLoading(''); }
  };

  // Remove member
  const handleRemoveMember = async (userId: string) => {
    if (!window.confirm('Remove this member from the team?')) return;
    try {
      await apiClient.delete(`teams/${id}/members/${userId}`);
      await fetchTeam();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed');
    }
  };

  const isLeader = team?.members.some(
    (m) => m.user.id === user?.id && m.role === 'Leader'
  );

  if (loading) {
    return <div className="feed-loading"><div className="spinner" /><p>Loading team...</p></div>;
  }
  if (error || !team) {
    return (
      <div className="page-container">
        <div className="auth-error" style={{ maxWidth: 500 }}><span>{error || 'Team not found'}</span></div>
      </div>
    );
  }

  return (
    <div className="page-container">
      {/* Header */}
      <div className="team-header">
        <div>
          <h1 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
            {team.name}
          </h1>
          <p className="page-subtitle">
            {team.idea_title} •{' '}
            <span
              className="team-link"
              onClick={() => navigate(`/ideas/${team.idea_id}`)}
            >View Idea →</span>
          </p>
          {team.description && (
            <p className="team-description">{team.description}</p>
          )}
        </div>
        <div className="team-header-stats">
          <div className="team-stat">
            <span className="team-stat-value">{team.active_member_count}</span>
            <span className="team-stat-label">Members</span>
          </div>
          <div className="team-stat">
            <span className="team-stat-value" style={{ color: team.is_open ? 'var(--success)' : 'var(--danger)' }}>
              {team.is_open ? 
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/></svg> 
                : 
                <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="3" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/></svg>
              }
            </span>
            <span className="team-stat-label" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              {team.is_open ? 'Open' : 'Closed'}
              {isLeader && (
                <button 
                  className="btn btn-sm btn-ghost" 
                  style={{ padding: '0 0.5rem', height: 'auto', minHeight: 'auto', fontSize: '0.75rem', textDecoration: 'underline' }}
                  onClick={async () => {
                    try {
                      await apiClient.patch(`teams/${team.id}`, { is_open: !team.is_open });
                      fetchTeam();
                    } catch (e) {
                      alert('Failed to toggle status');
                    }
                  }}
                >
                  Toggle
                </button>
              )}
            </span>
          </div>
        </div>
      </div>

      {/* Two-column layout */}
      <div className="team-grid">
        {/* Left: Members */}
        <div className="team-section">
          <h2 className="team-section-title">Members ({team.members.length})</h2>
          <div className="team-members-table">
            {team.members.map((m) => (
              <div key={m.id} className="team-member-row">
                <div className="team-member-info">
                  <div className="idea-card-avatar" style={{ width: 34, height: 34, fontSize: '0.7rem' }}>
                    {m.user.username.slice(0, 2).toUpperCase()}
                  </div>
                  <div>
                    <span className="team-member-name">{m.user.username}</span>
                    <span className="team-member-email">{m.user.email}</span>
                  </div>
                </div>
                <span className={`badge badge-sm ${ROLE_CLASS[m.role] || 'badge-neutral'}`}>{m.role}</span>
                <span className="team-member-date">{new Date(m.joined_at).toLocaleDateString()}</span>
                {isLeader && m.role !== 'Leader' && (
                  <button className="btn btn-sm btn-ghost"
                    onClick={() => handleRemoveMember(m.user.id)}
                    style={{ color: 'var(--danger)', fontSize: '0.75rem' }}>✕</button>
                )}
              </div>
            ))}
          </div>

          {/* Pending join requests */}
          {isLeader && team.pending_requests.length > 0 && (
            <div style={{ marginTop: 'var(--space-xl)' }}>
              <h3 className="team-section-title">Pending Requests ({team.pending_requests.length})</h3>
              {team.pending_requests.map((req) => (
                <div key={req.id} className="team-request-card card">
                  <div className="team-request-info">
                    <div className="idea-card-avatar" style={{ width: 30, height: 30, fontSize: '0.65rem' }}>
                      {req.user.username.slice(0, 2).toUpperCase()}
                    </div>
                    <div>
                      <span className="team-member-name">{req.user.username}</span>
                      <span className="team-member-email">{req.user.email}</span>
                    </div>
                  </div>
                  {req.message && (
                    <p className="team-request-message">"{req.message}"</p>
                  )}
                  {/* Skills */}
                  {req.user.skills.length > 0 && (
                    <div className="idea-card-tags" style={{ marginBottom: 8 }}>
                      {req.user.skills.map((s) => (
                        <span key={s.id} className="idea-tag" style={{ background: 'rgba(16,185,129,0.15)', color: '#34d399' }}>{s.name}</span>
                      ))}
                    </div>
                  )}
                  <div className="team-request-actions">
                    <button className="btn btn-sm btn-primary"
                      disabled={actionLoading === req.id}
                      onClick={() => handleJoinAction(req.id, 'approve')}>
                      {actionLoading === req.id ? '...' : '✓ Approve'}
                    </button>
                    <button className="btn btn-sm btn-ghost"
                      style={{ color: 'var(--danger)' }}
                      disabled={actionLoading === req.id}
                      onClick={() => handleJoinAction(req.id, 'reject')}>
                      ✕ Reject
                    </button>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Right: Skill Gap */}
        <div className="team-section">
          <h2 className="team-section-title">Skill Gap Analysis</h2>
          {skillGap ? (
            <div className="skill-gap">
              <div className="skill-gap-group">
                <h4 className="skill-gap-title" style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--success)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/></svg>
                  Present Skills
                </h4>
                <div className="idea-card-tags">
                  {skillGap.present.length === 0 ? (
                    <span className="detail-empty-text">None tracked</span>
                  ) : skillGap.present.map((s) => (
                    <span key={s.id} className="idea-tag" style={{ background: 'rgba(16,185,129,0.15)', color: '#34d399' }}>{s.name}</span>
                  ))}
                </div>
              </div>
              <div className="skill-gap-group">
                <h4 className="skill-gap-title" style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--danger)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><circle cx="12" cy="12" r="10"/><path d="m15 9-6 6"/><path d="m9 9 6 6"/></svg>
                  Missing Skills
                </h4>
                <div className="idea-card-tags">
                  {skillGap.missing.length === 0 ? (
                    <span className="detail-empty-text">All covered!</span>
                  ) : skillGap.missing.map((s) => (
                    <span key={s.id} className="idea-tag" style={{ background: 'rgba(239,68,68,0.15)', color: '#f87171' }}>{s.name}</span>
                  ))}
                </div>
              </div>
              <div className="skill-gap-group">
                <h4 className="skill-gap-title" style={{ display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                  <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="var(--primary)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>
                  Required Skills
                </h4>
                <div className="idea-card-tags">
                  {skillGap.required.length === 0 ? (
                    <span className="detail-empty-text">No requirements set</span>
                  ) : skillGap.required.map((s) => (
                    <span key={s.id} className="idea-tag" style={{ background: 'rgba(99,102,241,0.15)', color: '#818cf8' }}>{s.name}</span>
                  ))}
                </div>
              </div>
            </div>
          ) : (
            <div className="empty-state" style={{ padding: 'var(--space-lg)' }}>
              <p className="empty-state-text">Skill gap data unavailable.</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default TeamDashboardPage;
