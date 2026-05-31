/**
 * ProblemBoardPage — Lists problems grouped by severity with filters.
 *
 * FEATURES:
 * - Problems grouped by severity (Critical → High → Medium → Low)
 * - Each row: title, type badge, severity dot, reporter, date, proposal count
 * - Filter bar: by status, type, severity
 * - Click row → opens problem detail panel with proposal thread
 * - "Report Problem" button → form modal
 *
 * API CALLS:
 * - GET  /api/v1/problems                   → list problems
 * - GET  /api/v1/problems/{id}              → problem detail
 * - POST /api/v1/problems                   → report problem
 * - POST /api/v1/problems/{id}/proposals    → submit proposal
 * - PATCH /api/v1/proposals/{id}/accept     → accept proposal
 */

import React, { useState, useEffect, useCallback } from 'react';
import apiClient from '../api/client';
import { useAuth } from '../store/AuthContext';

interface ProblemItem {
  id: string; title: string; type: string; severity: string; status: string;
  reporter: string; reporter_username: string;
  task: string | null; phase: string | null; plan: string | null;
  proposal_count: number; reported_at: string;
}
interface ProposalItem {
  id: string; proposer: string; proposer_username: string;
  description: string; status: string; is_locked: boolean; proposed_at: string;
}
interface ProblemDetail extends ProblemItem {
  description: string;
  task_title: string | null; phase_name: string | null; plan_title: string | null;
  proposals: ProposalItem[];
}

const SEVERITY_ORDER = ['Critical', 'High', 'Medium', 'Low'];
const SEVERITY_DOT: Record<string, string> = {
  Critical: 'var(--danger)', High: 'var(--warning)', Medium: 'var(--info)', Low: 'var(--gray-400)',
};
const TYPE_CLASS: Record<string, string> = {
  Technical: 'badge-info', Resource: 'badge-warning', Schedule: 'badge-primary',
  Interpersonal: 'badge-neutral', External: 'badge-danger',
};

const ProblemBoardPage: React.FC = () => {
  const { user } = useAuth();
  const [problems, setProblems] = useState<ProblemItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  // Filters
  const [statusFilter, setStatusFilter] = useState('');
  const [typeFilter, setTypeFilter] = useState('');
  const [severityFilter, setSeverityFilter] = useState('');

  // Detail panel
  const [selectedProblem, setSelectedProblem] = useState<ProblemDetail | null>(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Report modal
  const [showModal, setShowModal] = useState(false);
  const [formData, setFormData] = useState({
    title: '', description: '', type: 'Technical', severity: 'Medium',
    task: '', phase: '', plan: '',
  });
  const [formSubmitting, setFormSubmitting] = useState(false);

  // Proposal form
  const [proposalText, setProposalText] = useState('');
  const [proposalSubmitting, setProposalSubmitting] = useState(false);

  // Fetch problems
  const fetchProblems = useCallback(async () => {
    try {
      setLoading(true);
      const params: Record<string, string> = {};
      if (statusFilter) params.status = statusFilter;
      if (typeFilter) params.type = typeFilter;
      if (severityFilter) params.severity = severityFilter;
      const res = await apiClient.get('problems', { params });
      if (res.data.status === 'success') setProblems(res.data.data || []);
    } catch { setError('Failed to load problems.'); }
    finally { setLoading(false); }
  }, [statusFilter, typeFilter, severityFilter]);

  useEffect(() => { fetchProblems(); }, [fetchProblems]);

  // Open detail
  const openDetail = async (problemId: string) => {
    setDetailLoading(true);
    try {
      const res = await apiClient.get(`problems/${problemId}`);
      if (res.data.status === 'success') setSelectedProblem(res.data.data);
    } catch { alert('Failed to load problem detail'); }
    finally { setDetailLoading(false); }
  };

  // Report problem
  const handleReport = async () => {
    if (!formData.title.trim() || !formData.description.trim()) return;
    setFormSubmitting(true);
    try {
      const payload: any = {
        title: formData.title, description: formData.description,
        type: formData.type, severity: formData.severity,
      };
      if (formData.task) payload.task = formData.task;
      if (formData.phase) payload.phase = formData.phase;
      if (formData.plan) payload.plan = formData.plan;
      await apiClient.post('problems', payload);
      setShowModal(false);
      setFormData({ title: '', description: '', type: 'Technical', severity: 'Medium', task: '', phase: '', plan: '' });
      await fetchProblems();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to report');
    } finally { setFormSubmitting(false); }
  };

  // Submit proposal
  const handleProposal = async () => {
    if (!proposalText.trim() || !selectedProblem) return;
    setProposalSubmitting(true);
    try {
      await apiClient.post(`problems/${selectedProblem.id}/proposals`, { description: proposalText });
      setProposalText('');
      openDetail(selectedProblem.id);
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed');
    } finally { setProposalSubmitting(false); }
  };

  // Accept proposal
  const handleAccept = async (proposalId: string) => {
    try {
      await apiClient.patch(`proposals/${proposalId}/accept`);
      if (selectedProblem) openDetail(selectedProblem.id);
      fetchProblems();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed');
    }
  };

  // Group problems by severity
  const grouped = SEVERITY_ORDER.map((sev) => ({
    severity: sev,
    items: problems.filter((p) => p.severity === sev),
  })).filter((g) => g.items.length > 0);

  return (
    <div className="page-container">
      <div className="feed-header">
        <div>
          <h1 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><rect width="8" height="4" x="8" y="2" rx="1" ry="1"/><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><path d="M12 11v6"/><path d="M12 17h.01"/></svg>
            Problem Board
          </h1>
          <p className="page-subtitle">Track issues and solution proposals</p>
        </div>
        <button className="btn btn-primary" onClick={() => setShowModal(true)} id="report-problem-btn">
          + Report Problem
        </button>
      </div>

      {/* Filters */}
      <div className="feed-filters" id="problem-filters">
        <select className="form-select feed-select" value={statusFilter} onChange={(e) => setStatusFilter(e.target.value)}>
          <option value="">All Statuses</option>
          <option value="Open">Open</option>
          <option value="InProgress">In Progress</option>
          <option value="Resolved">Resolved</option>
          <option value="Closed">Closed</option>
        </select>
        <select className="form-select feed-select" value={typeFilter} onChange={(e) => setTypeFilter(e.target.value)}>
          <option value="">All Types</option>
          <option value="Technical">Technical</option>
          <option value="Resource">Resource</option>
          <option value="Schedule">Schedule</option>
          <option value="Interpersonal">Interpersonal</option>
          <option value="External">External</option>
        </select>
        <select className="form-select feed-select" value={severityFilter} onChange={(e) => setSeverityFilter(e.target.value)}>
          <option value="">All Severities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>
      </div>

      {/* Loading */}
      {loading && <div className="feed-loading"><div className="spinner" /><p>Loading problems...</p></div>}

      {/* Error */}
      {error && <div className="auth-error" style={{ maxWidth: 500 }}><span>{error}</span></div>}

      {/* Problem list grouped by severity */}
      {!loading && grouped.length === 0 && !error && (
        <div className="empty-state">
          <div className="empty-state-icon">
            <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round"><path d="M22 11.08V12a10 10 0 1 1-5.93-9.14"/><path d="m9 11 3 3L22 4"/></svg>
          </div>
          <p className="empty-state-title">No problems found</p>
          <p className="empty-state-text">Everything is running smoothly!</p>
        </div>
      )}

      {!loading && grouped.map((group) => (
        <div key={group.severity} className="problem-group">
          <h3 className="problem-group-title">
            <span className="problem-severity-dot" style={{ background: SEVERITY_DOT[group.severity] }} />
            {group.severity} ({group.items.length})
          </h3>
          <div className="problem-table">
            {group.items.map((p) => (
              <div key={p.id} className="problem-row" onClick={() => openDetail(p.id)} id={`problem-${p.id}`}>
                <span className="problem-severity-dot-sm" style={{ background: SEVERITY_DOT[p.severity] }} />
                <span className="problem-row-title">{p.title}</span>
                <span className={`badge badge-sm ${TYPE_CLASS[p.type] || 'badge-neutral'}`}>{p.type}</span>
                <span className={`badge badge-sm ${p.status === 'Open' ? 'badge-danger' : p.status === 'Resolved' ? 'badge-success' : 'badge-neutral'}`}>{p.status}</span>
                <span className="problem-row-reporter">{p.reporter_username}</span>
                <span className="problem-row-date">{new Date(p.reported_at).toLocaleDateString()}</span>
                <span className="problem-row-proposals" style={{ display: 'flex', alignItems: 'center', gap: '0.2rem' }}>
                  <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M9 18h6"/><path d="M10 22h4"/><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1.45.62 2.84 1.5 3.5.76.76 1.23 1.52 1.41 2.5"/></svg>
                  {p.proposal_count}
                </span>
              </div>
            ))}
          </div>
        </div>
      ))}

      {/* Detail panel */}
      {selectedProblem && (
        <div className="drawer-overlay" onClick={() => setSelectedProblem(null)}>
          <div className="drawer" onClick={(e) => e.stopPropagation()}>
            <div className="drawer-header">
              <h2 className="drawer-title">Problem Detail</h2>
              <button className="btn btn-ghost btn-icon" onClick={() => setSelectedProblem(null)}>✕</button>
            </div>
            {detailLoading ? (
              <div className="feed-loading"><div className="spinner" /></div>
            ) : (
              <div className="drawer-body">
                <h3 className="drawer-task-title">{selectedProblem.title}</h3>
                <div className="drawer-badges">
                  <span className="problem-severity-dot" style={{ background: SEVERITY_DOT[selectedProblem.severity] }} />
                  <span className={`badge ${TYPE_CLASS[selectedProblem.type] || ''}`}>{selectedProblem.type}</span>
                  <span className={`badge ${selectedProblem.status === 'Open' ? 'badge-danger' : 'badge-success'}`}>{selectedProblem.status}</span>
                </div>
                <p className="drawer-text" style={{ marginBottom: 'var(--space-lg)' }}>{selectedProblem.description}</p>

                {/* Context */}
                <div className="drawer-meta-grid">
                  <div className="drawer-meta-item">
                    <span className="drawer-meta-label">Reporter</span>
                    <span className="drawer-meta-value">{selectedProblem.reporter_username}</span>
                  </div>
                  <div className="drawer-meta-item">
                    <span className="drawer-meta-label">Scope</span>
                    <span className="drawer-meta-value">
                      {selectedProblem.task_title || selectedProblem.phase_name || selectedProblem.plan_title || '—'}
                    </span>
                  </div>
                </div>

                {/* Proposals */}
                <div className="drawer-section">
                  <h4 className="drawer-section-title">Solution Proposals ({selectedProblem.proposals.length})</h4>
                  {selectedProblem.proposals.map((prop) => (
                    <div key={prop.id} className="proposal-item card" style={{ marginBottom: 'var(--space-sm)', padding: 'var(--space-md)' }}>
                      <div style={{ display: 'flex', justifyContent: 'space-between', marginBottom: 6 }}>
                        <span style={{ fontWeight: 600, fontSize: '0.85rem' }}>{prop.proposer_username}</span>
                        <span className={`badge badge-sm ${prop.status === 'Accepted' ? 'badge-success' : prop.status === 'Rejected' ? 'badge-danger' : 'badge-neutral'}`}>
                          {prop.status}{prop.is_locked ? ' 🔒' : ''}
                        </span>
                      </div>
                      <p style={{ fontSize: '0.85rem', color: 'var(--text-secondary)', marginBottom: 6 }}>{prop.description}</p>
                      {prop.status === 'Pending' && user?.role !== 'Mentor' && (
                        <button className="btn btn-sm btn-success" onClick={() => handleAccept(prop.id)}>✓ Accept</button>
                      )}
                    </div>
                  ))}

                  {/* Add proposal */}
                  {selectedProblem.status !== 'Closed' && selectedProblem.status !== 'Resolved' && (
                    <div style={{ marginTop: 'var(--space-md)' }}>
                      <textarea className="form-input form-textarea" placeholder="Propose a solution..."
                        value={proposalText} onChange={(e) => setProposalText(e.target.value)}
                        rows={3} style={{ fontSize: '0.85rem', marginBottom: 8 }} />
                      <button className="btn btn-sm btn-primary" onClick={handleProposal}
                        disabled={proposalSubmitting}>
                        {proposalSubmitting ? '...' : 'Submit Proposal'}
                      </button>
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Report Problem Modal */}
      {showModal && (
        <div className="drawer-overlay" onClick={() => setShowModal(false)}>
          <div className="modal" onClick={(e) => e.stopPropagation()}>
            <div className="modal-header">
              <h2 className="modal-title">Report Problem</h2>
              <button className="btn btn-ghost btn-icon" onClick={() => setShowModal(false)}>✕</button>
            </div>
            <div className="modal-body">
              <div className="form-group">
                <label className="form-label">Title</label>
                <input className="form-input" value={formData.title} onChange={(e) => setFormData({ ...formData, title: e.target.value })} />
              </div>
              <div className="form-group">
                <label className="form-label">Description</label>
                <textarea className="form-input form-textarea" rows={4} value={formData.description} onChange={(e) => setFormData({ ...formData, description: e.target.value })} />
              </div>
              <div className="form-row">
                <div className="form-group">
                  <label className="form-label">Type</label>
                  <select className="form-select" value={formData.type} onChange={(e) => setFormData({ ...formData, type: e.target.value })}>
                    <option value="Technical">Technical</option>
                    <option value="Resource">Resource</option>
                    <option value="Schedule">Schedule</option>
                    <option value="Interpersonal">Interpersonal</option>
                    <option value="External">External</option>
                  </select>
                </div>
                <div className="form-group">
                  <label className="form-label">Severity</label>
                  <select className="form-select" value={formData.severity} onChange={(e) => setFormData({ ...formData, severity: e.target.value })}>
                    <option value="Low">Low</option>
                    <option value="Medium">Medium</option>
                    <option value="High">High</option>
                    <option value="Critical">Critical</option>
                  </select>
                </div>
              </div>
              <div className="form-group">
                <label className="form-label">Plan ID <span className="form-label-optional">(UUID)</span></label>
                <input className="form-input" placeholder="Paste plan UUID" value={formData.plan}
                  onChange={(e) => setFormData({ ...formData, plan: e.target.value })} />
              </div>
            </div>
            <div className="modal-footer">
              <button className="btn btn-secondary" onClick={() => setShowModal(false)}>Cancel</button>
              <button className="btn btn-primary" onClick={handleReport} disabled={formSubmitting}>
                {formSubmitting ? '...' : 'Report Problem'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default ProblemBoardPage;
