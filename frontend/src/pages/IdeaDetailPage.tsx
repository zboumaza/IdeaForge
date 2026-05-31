/**
 * IdeaDetailPage — Full detail view for a single idea.
 *
 * SECTIONS:
 * - Header: title, author, status badge, visibility badge
 * - Description: rendered as text (Markdown support later)
 * - Tab bar: Overview | Team | Feedback
 * - Overview tab: endorsement list, tags, creation date
 * - Team tab: member table, join button
 * - Feedback tab: mentor feedback thread with rating stars
 * - Sticky action bar for author: Edit, Submit, Create Plan
 *
 * API CALLS:
 * - GET  /api/v1/ideas/{id}              → idea detail
 * - GET  /api/v1/ideas/{id}/feedback     → feedback list
 * - POST /api/v1/ideas/{id}/endorse      → endorse
 * - POST /api/v1/teams/{id}/join-requests → join team
 */

import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import apiClient from '../api/client';
import { useAuth } from '../store/AuthContext';

/* ─── Types matching serializer output ─────────────────────── */
interface Tag { id: string; name: string; }
interface UserData {
  id: string; username: string; email: string;
  bio: string | null; avatar_url: string | null;
  is_admin: boolean; role: string;
  skills: { id: string; name: string; domain: string }[];
}
interface Endorsement { id: string; user: string; username: string; created_at: string; }
interface IdeaDetail {
  id: string; title: string; description: string;
  visibility: string; status: string;
  author: UserData;
  endorsement_count: number; endorsements: Endorsement[];
  tags: Tag[];
  created_at: string; updated_at: string;
}
interface FeedbackData {
  id: string; author: string; author_username: string;
  idea: string; content: string; rating: number; created_at: string;
}

const STATUS_CLASS: Record<string, string> = {
  Draft: 'badge-draft', Submitted: 'badge-submitted',
  UnderReview: 'badge-underreview', Active: 'badge-active',
  Completed: 'badge-completed', Archived: 'badge-archived',
};
const VIS_CLASS: Record<string, string> = {
  Public: 'badge-success', Institution: 'badge-info', Private: 'badge-warning',
};

const IdeaDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();
  const navigate = useNavigate();

  const [idea, setIdea] = useState<IdeaDetail | null>(null);
  const [feedbacks, setFeedbacks] = useState<FeedbackData[]>([]);
  const [activeTab, setActiveTab] = useState<'overview' | 'team' | 'feedback'>('overview');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [actionLoading, setActionLoading] = useState('');

  // Fix 3 additions:
  const [teams, setTeams] = useState<any[]>([]);
  const [teamsLoading, setTeamsLoading] = useState(false);
  const [creatingTeam, setCreatingTeam] = useState(false);
  const [newTeamName, setNewTeamName] = useState('');
  const [newTeamDesc, setNewTeamDesc] = useState('');
  const [newTeamIsOpen, setNewTeamIsOpen] = useState(true);

  const [editMode, setEditMode] = useState(false);
  const [editForm, setEditForm] = useState({ title: '', description: '', visibility: 'Public' });

  // ─── Fetch idea detail ──────────────────────────────────
  const fetchIdea = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get(`ideas/${id}`);
      if (res.data.status === 'success') {
        setIdea(res.data.data);
        setEditForm({
          title: res.data.data.title,
          description: res.data.data.description,
          visibility: res.data.data.visibility
        });
      }
    } catch { setError('Failed to load idea.'); }
    finally { setLoading(false); }
  }, [id]);

  // ─── Fetch feedback ─────────────────────────────────────
  const fetchFeedback = useCallback(async () => {
    try {
      const res = await apiClient.get(`ideas/${id}/feedback`);
      if (res.data.status === 'success') setFeedbacks(res.data.data || []);
    } catch { /* silent */ }
  }, [id]);

  // ─── Fetch teams ────────────────────────────────────────
  const fetchTeams = useCallback(async () => {
    setTeamsLoading(true);
    try {
      const res = await apiClient.get(`ideas/${id}/teams`);
      if (res.data.status === 'success') {
        setTeams(res.data.data || []);
      }
    } catch { /* silent */ }
    finally { setTeamsLoading(false); }
  }, [id]);

  useEffect(() => {
    fetchIdea();
    fetchFeedback();
    fetchTeams();
  }, [fetchIdea, fetchFeedback, fetchTeams]);

  // ─── Actions ────────────────────────────────────────────
  const handleEndorse = async () => {
    try {
      setActionLoading('endorse');
      await apiClient.post(`ideas/${id}/endorse`);
      await fetchIdea();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to endorse');
    } finally { setActionLoading(''); }
  };

  const handleSubmit = async () => {
    try {
      setActionLoading('submit');
      await apiClient.patch(`ideas/${id}`, { action: 'submit' });
      await fetchIdea();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to submit');
    } finally { setActionLoading(''); }
  };

  const handleCreatePlan = async () => {
    if (!idea) return;
    try {
      setActionLoading('plan');
      const res = await apiClient.post(`ideas/${id}/plans`, {
        title: `${idea.title} — Plan`,
        start_date: new Date().toISOString().split('T')[0],
        end_date: new Date(Date.now() + 90*24*60*60*1000).toISOString().split('T')[0]
      });
      if (res.data.status === 'success') {
        navigate(`/plans/${res.data.data.id}`);
      }
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to create plan');
    } finally { setActionLoading(''); }
  };

  const handleSaveEdit = async () => {
    try {
      setActionLoading('edit');
      await apiClient.patch(`ideas/${id}`, editForm);
      setEditMode(false);
      await fetchIdea();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to update idea');
    } finally {
      setActionLoading('');
    }
  };

  const handleCreateTeam = async () => {
    if (!newTeamName.trim()) return;
    try {
      setActionLoading('create_team');
      await apiClient.post(`ideas/${id}/teams`, {
        name: newTeamName,
        description: newTeamDesc,
        is_open: newTeamIsOpen
      });
      setCreatingTeam(false);
      setNewTeamName('');
      setNewTeamDesc('');
      setNewTeamIsOpen(true);
      await fetchTeams();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to create team');
    } finally {
      setActionLoading('');
    }
  };

  const handleRequestJoin = async (teamId: string) => {
    try {
      setActionLoading(`join_${teamId}`);
      await apiClient.post(`teams/${teamId}/join-requests`, { message: "I want to join this team" });
      alert("Request Sent ✓");
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to send request');
    } finally {
      setActionLoading('');
    }
  };

  const isAuthor = user?.id === idea?.author?.id;
  const isAdmin = user?.is_admin;
  const isMentor = user?.role === 'Mentor';

  if (loading) {
    return (
      <div className="feed-loading">
        <div className="spinner" />
        <p>Loading idea...</p>
      </div>
    );
  }
  if (error || !idea) {
    return (
      <div className="page-container">
        <div className="auth-error" style={{ maxWidth: 500 }}>
          <span>{error || 'Idea not found'}</span>
        </div>
      </div>
    );
  }

  const initials = idea.author.username.slice(0, 2).toUpperCase();

  return (
    <div className="page-container">
      {/* ─── Header ──────────────────────────────────────── */}
      <div className="detail-header">
        <button className="btn btn-ghost btn-sm" onClick={() => navigate(-1)}>
          ← Back
        </button>
        <div className="detail-header-main">
          <div className="detail-header-top">
            <span className={`badge ${STATUS_CLASS[idea.status] || 'badge-neutral'}`}>{idea.status}</span>
            <span className={`badge ${VIS_CLASS[idea.visibility] || 'badge-neutral'}`}>{idea.visibility}</span>
          </div>
          <h1 className="detail-title">{idea.title}</h1>
          <div className="detail-author">
            <div className="idea-card-avatar">{initials}</div>
            <div>
              <span className="detail-author-name">{idea.author.username}</span>
              <span className="detail-author-date">
                Posted {new Date(idea.created_at).toLocaleDateString()}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* ─── Description / Edit Form ─────────────────────── */}
      <div className="detail-description card">
        {editMode ? (
          <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
            <input
              className="form-input"
              value={editForm.title}
              onChange={(e) => setEditForm({ ...editForm, title: e.target.value })}
              placeholder="Idea Title"
            />
            <textarea
              className="form-input"
              style={{ minHeight: '150px' }}
              value={editForm.description}
              onChange={(e) => setEditForm({ ...editForm, description: e.target.value })}
              placeholder="Idea Description"
            />
            <select
              className="form-input"
              value={editForm.visibility}
              onChange={(e) => setEditForm({ ...editForm, visibility: e.target.value })}
            >
              <option value="Public">Public</option>
              <option value="Institution">Institution</option>
              <option value="Private">Private</option>
            </select>
            <div style={{ display: 'flex', gap: '0.5rem' }}>
              <button
                className="btn btn-primary btn-sm"
                onClick={handleSaveEdit}
                disabled={actionLoading === 'edit'}
              >
                {actionLoading === 'edit' ? 'Saving...' : 'Save'}
              </button>
              <button
                className="btn btn-ghost btn-sm"
                onClick={() => setEditMode(false)}
              >
                Cancel
              </button>
            </div>
          </div>
        ) : (
          <p style={{ whiteSpace: 'pre-wrap', lineHeight: 1.7, color: 'var(--text-secondary)' }}>
            {idea.description}
          </p>
        )}
      </div>

      {/* ─── Tab Bar ─────────────────────────────────────── */}
      <div className="tabs" id="idea-tabs">
        <button
          className={`tab ${activeTab === 'overview' ? 'active' : ''}`}
          onClick={() => setActiveTab('overview')}
        >Overview</button>
        <button
          className={`tab ${activeTab === 'team' ? 'active' : ''}`}
          onClick={() => setActiveTab('team')}
        >Team</button>
        <button
          className={`tab ${activeTab === 'feedback' ? 'active' : ''}`}
          onClick={() => setActiveTab('feedback')}
        >Feedback</button>
      </div>

      {/* ─── Overview Tab ────────────────────────────────── */}
      {activeTab === 'overview' && (
        <div className="detail-tab-content">
          {/* Stats row */}
          <div className="detail-stats-row">
            <div className="detail-stat card">
              <span className="detail-stat-value">{idea.endorsement_count}</span>
              <span className="detail-stat-label">Endorsements</span>
            </div>
            <div className="detail-stat card">
              <span className="detail-stat-value">{idea.tags.length}</span>
              <span className="detail-stat-label">Tags</span>
            </div>
          </div>

          {/* Tags */}
          {idea.tags.length > 0 && (
            <div className="detail-section">
              <h3 className="detail-section-title">Tags</h3>
              <div className="idea-card-tags">
                {idea.tags.map((tag) => (
                  <span key={tag.id} className="idea-tag" style={{
                    background: 'rgba(99,102,241,0.15)', color: '#818cf8'
                  }}>{tag.name}</span>
                ))}
              </div>
            </div>
          )}

          {/* Endorsement list */}
          <div className="detail-section">
            <h3 className="detail-section-title">
              Endorsements ({idea.endorsements.length})
            </h3>
            {idea.endorsements.length === 0 ? (
              <p className="detail-empty-text">No endorsements yet. Be the first!</p>
            ) : (
              <div className="detail-endorsement-list">
                {idea.endorsements.map((e) => (
                  <div key={e.id} className="detail-endorsement-item">
                    <div className="idea-card-avatar" style={{ width: 28, height: 28, fontSize: '0.65rem' }}>
                      {e.username.slice(0, 2).toUpperCase()}
                    </div>
                    <span className="detail-endorsement-name">{e.username}</span>
                    <span className="detail-endorsement-date">
                      {new Date(e.created_at).toLocaleDateString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* ─── Team Tab ────────────────────────────────────── */}
      {activeTab === 'team' && (
        <div className="detail-tab-content">
          {isAuthor && (
            <div style={{ marginBottom: '1rem' }}>
              {!creatingTeam ? (
                <button className="btn btn-primary btn-sm" onClick={() => setCreatingTeam(true)}>
                  + Create Team
                </button>
              ) : (
                <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', padding: '1rem' }}>
                  <h4>Create New Team</h4>
                  <input
                    className="form-input"
                    placeholder="Team Name (Required)"
                    value={newTeamName}
                    onChange={(e) => setNewTeamName(e.target.value)}
                  />
                  <textarea
                    className="form-input"
                    placeholder="Description (Optional)"
                    value={newTeamDesc}
                    onChange={(e) => setNewTeamDesc(e.target.value)}
                  />
                  <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', color: 'var(--text-secondary)' }}>
                    <input
                      type="checkbox"
                      checked={newTeamIsOpen}
                      onChange={(e) => setNewTeamIsOpen(e.target.checked)}
                    />
                    Team is open for members to join
                  </label>
                  <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem' }}>
                    <button
                      className="btn btn-primary btn-sm"
                      onClick={handleCreateTeam}
                      disabled={actionLoading === 'create_team' || !newTeamName.trim()}
                    >
                      {actionLoading === 'create_team' ? 'Creating...' : 'Create'}
                    </button>
                    <button
                      className="btn btn-ghost btn-sm"
                      onClick={() => setCreatingTeam(false)}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              )}
            </div>
          )}

          {teamsLoading ? (
            <p>Loading teams...</p>
          ) : teams.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">👥</div>
              <p className="empty-state-title">No teams created yet</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {teams.map((team: any) => {
                const isMember = team.members?.some((m: any) => m.user?.id === user?.id);
                return (
                  <div key={team.id} className="card" style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start' }}>
                    <div>
                      <h3 style={{ margin: '0 0 0.5rem 0', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                        {team.name}
                        <span className={`badge ${team.is_open ? 'badge-success' : 'badge-neutral'}`}>
                          {team.is_open ? 'Open' : 'Closed'}
                        </span>
                      </h3>
                      <p style={{ color: 'var(--text-secondary)', margin: '0 0 0.5rem 0' }}>{team.description}</p>
                      <span style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
                        Members: {team.members?.length || 0}
                      </span>
                    </div>
                    <div style={{ display: 'flex', flexDirection: 'column', gap: '0.5rem', alignItems: 'flex-end' }}>
                      <button className="btn btn-secondary btn-sm" onClick={() => navigate(`/teams/${team.id}`)}>
                        View Team
                      </button>
                      {team.is_open && !isMember && (
                        <button
                          className="btn btn-primary btn-sm"
                          onClick={() => handleRequestJoin(team.id)}
                          disabled={actionLoading === `join_${team.id}`}
                        >
                          {actionLoading === `join_${team.id}` ? 'Sending...' : 'Request to Join'}
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      )}

      {/* ─── Feedback Tab ────────────────────────────────── */}
      {activeTab === 'feedback' && (
        <div className="detail-tab-content">
          {feedbacks.length === 0 ? (
            <div className="empty-state">
              <div className="empty-state-icon">💬</div>
              <p className="empty-state-title">No feedback yet</p>
              <p className="empty-state-text">
                {isMentor
                  ? 'You can provide feedback on this idea.'
                  : 'Mentors will provide feedback once the idea is under review.'}
              </p>
            </div>
          ) : (
            <div className="feedback-list">
              {feedbacks.map((fb) => (
                <div key={fb.id} className="feedback-item card">
                  <div className="feedback-header">
                    <div className="idea-card-author">
                      <div className="idea-card-avatar" style={{ width: 28, height: 28, fontSize: '0.65rem' }}>
                        {fb.author_username.slice(0, 2).toUpperCase()}
                      </div>
                      <div>
                        <span className="idea-card-author-name">{fb.author_username}</span>
                        <span className="idea-card-time">{new Date(fb.created_at).toLocaleDateString()}</span>
                      </div>
                    </div>
                    <div className="feedback-rating">
                      {[1, 2, 3, 4, 5].map((star) => (
                        <span key={star} className={`feedback-star ${star <= fb.rating ? 'filled' : ''}`}>★</span>
                      ))}
                    </div>
                  </div>
                  <p className="feedback-content">{fb.content}</p>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {/* ─── Sticky Action Bar ───────────────────────────── */}
      <div className="detail-actions" id="idea-actions">
        {/* Anyone can endorse (except own idea) */}
        {!isAuthor && (
          <button
            className="btn btn-secondary"
            onClick={handleEndorse}
            disabled={actionLoading === 'endorse'}
          >
            {actionLoading === 'endorse' ? '...' : `💜 Endorse (${idea.endorsement_count})`}
          </button>
        )}

        {/* Author-only actions */}
        {(isAuthor || isAdmin) && (idea.status === 'Draft' || idea.status === 'Submitted') && (
          <button
            className="btn btn-secondary"
            onClick={() => {
              setEditForm({
                title: idea.title,
                description: idea.description,
                visibility: idea.visibility
              });
              setEditMode(true);
            }}
          >✏️ Edit</button>
        )}

        {isAuthor && idea.status === 'Draft' && (
          <button
            className="btn btn-primary"
            onClick={handleSubmit}
            disabled={actionLoading === 'submit'}
          >
            {actionLoading === 'submit' ? '...' : '📤 Submit for Review'}
          </button>
        )}

        {/* Create Plan — show for author on non-Draft ideas. Backend enforces BR-1 */}
        {(isAuthor) && idea.status !== 'Draft' && idea.status !== 'Archived' && (
          <button
            className="btn btn-primary"
            onClick={handleCreatePlan}
            disabled={actionLoading === 'plan'}
          >
            {actionLoading === 'plan' ? 'Creating...' : '📋 Create Plan'}
          </button>
        )}

        {/* Mentor: Provide Feedback */}
        {isMentor && (
          <button
            className="btn btn-secondary"
            onClick={() => setActiveTab('feedback')}
          >💬 Provide Feedback</button>
        )}
      </div>
    </div>
  );
};

export default IdeaDetailPage;
