/**
 * TaskDetailDrawer — Side panel showing full task details.
 *
 * SHOWS:
 * - Task title, description, type, priority, status
 * - Assignees with assign button (Leader only)
 * - Sub-tasks checklist
 * - Effort log table + "Log Effort" button
 * - Comment thread (placeholder)
 *
 * API CALLS:
 * - GET    /api/v1/tasks/{id}            → task detail
 * - POST   /api/v1/tasks/{id}/effort-logs → log effort
 * - POST   /api/v1/tasks/{id}/subtasks   → create sub-task
 */

import React, { useState, useEffect } from 'react';
import apiClient from '../api/client';

interface TaskDrawerProps {
  taskId: string | null;
  onClose: () => void;
  isLeader: boolean;
}

interface SubTask { id: string; title: string; is_done: boolean; created_at: string; }
interface EffortLogItem {
  id: string; task: string; user: string; username: string;
  date: string; hours: string; notes: string; created_at: string;
}
interface Assignee { id: string; username: string; }
interface TaskDetail {
  id: string; title: string; description: string;
  type: string; priority: string; status: string;
  estimated_effort: string | null; actual_effort: string | null;
  due_date: string | null;
  assignees: Assignee[]; subtasks: SubTask[];
  effort_logs: EffortLogItem[];
  phase_name: string; plan_title: string;
}

const PRIORITY_CLASS: Record<string, string> = {
  Low: 'badge-low', Medium: 'badge-medium', High: 'badge-high', Critical: 'badge-critical',
};
const STATUS_CLASS: Record<string, string> = {
  Backlog: 'badge-neutral', InProgress: 'badge-info', InReview: 'badge-warning',
  Done: 'badge-success', Blocked: 'badge-danger',
};

const TaskDetailDrawer: React.FC<TaskDrawerProps> = ({ taskId, onClose, isLeader }) => {
  const [task, setTask] = useState<TaskDetail | null>(null);
  const [loading, setLoading] = useState(true);
  const [newSubtask, setNewSubtask] = useState('');
  const [effortDate, setEffortDate] = useState(new Date().toISOString().split('T')[0]);
  const [effortHours, setEffortHours] = useState('');
  const [effortNotes, setEffortNotes] = useState('');
  const [submitting, setSubmitting] = useState('');

  useEffect(() => {
    if (!taskId) return;
    const fetchTask = async () => {
      setLoading(true);
      try {
        const res = await apiClient.get(`tasks/${taskId}`);
        if (res.data.status === 'success') setTask(res.data.data);
      } catch { /* silent */ }
      finally { setLoading(false); }
    };
    fetchTask();
  }, [taskId]);

  const handleAddSubtask = async () => {
    if (!newSubtask.trim() || !taskId) return;
    setSubmitting('subtask');
    try {
      await apiClient.post(`tasks/${taskId}/subtasks`, { title: newSubtask.trim() });
      setNewSubtask('');
      const res = await apiClient.get(`tasks/${taskId}`);
      if (res.data.status === 'success') setTask(res.data.data);
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed');
    } finally { setSubmitting(''); }
  };

  const handleLogEffort = async () => {
    if (!effortHours || !taskId) return;
    setSubmitting('effort');
    try {
      await apiClient.post(`tasks/${taskId}/effort-logs`, {
        date: effortDate, hours: parseFloat(effortHours), notes: effortNotes,
      });
      setEffortHours(''); setEffortNotes('');
      const res = await apiClient.get(`tasks/${taskId}`);
      if (res.data.status === 'success') setTask(res.data.data);
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed');
    } finally { setSubmitting(''); }
  };

  if (!taskId) return null;

  return (
    <div className="drawer-overlay" onClick={onClose}>
      <div className="drawer" onClick={(e) => e.stopPropagation()} id="task-detail-drawer">
        {/* Header */}
        <div className="drawer-header">
          <h2 className="drawer-title">Task Detail</h2>
          <button className="btn btn-ghost btn-icon" onClick={onClose}>✕</button>
        </div>

        {loading ? (
          <div className="feed-loading"><div className="spinner" /></div>
        ) : !task ? (
          <p style={{ padding: '24px', color: 'var(--text-muted)' }}>Task not found</p>
        ) : (
          <div className="drawer-body">
            {/* Title & badges */}
            <h3 className="drawer-task-title">{task.title}</h3>
            <div className="drawer-badges">
              <span className={`badge ${STATUS_CLASS[task.status] || 'badge-neutral'}`}>{task.status}</span>
              <span className={`badge ${PRIORITY_CLASS[task.priority] || 'badge-neutral'}`}>{task.priority}</span>
              <span className="badge badge-neutral">{task.type}</span>
            </div>

            {/* Description */}
            {task.description && (
              <div className="drawer-section">
                <h4 className="drawer-section-title">Description</h4>
                <p className="drawer-text">{task.description}</p>
              </div>
            )}

            {/* Meta info */}
            <div className="drawer-meta-grid">
              <div className="drawer-meta-item">
                <span className="drawer-meta-label">Phase</span>
                <span className="drawer-meta-value">{task.phase_name}</span>
              </div>
              <div className="drawer-meta-item">
                <span className="drawer-meta-label">Due Date</span>
                <span className="drawer-meta-value">{task.due_date || 'Not set'}</span>
              </div>
              <div className="drawer-meta-item">
                <span className="drawer-meta-label">Estimated</span>
                <span className="drawer-meta-value">{task.estimated_effort ? `${task.estimated_effort}h` : '—'}</span>
              </div>
              <div className="drawer-meta-item">
                <span className="drawer-meta-label">Actual</span>
                <span className="drawer-meta-value">{task.actual_effort ? `${task.actual_effort}h` : '—'}</span>
              </div>
            </div>

            {/* Assignees */}
            <div className="drawer-section">
              <h4 className="drawer-section-title">Assignees</h4>
              {task.assignees.length === 0 ? (
                <p className="drawer-text" style={{ color: 'var(--text-muted)' }}>No assignees</p>
              ) : (
                <div className="drawer-assignees">
                  {task.assignees.map((a) => (
                    <div key={a.id} className="drawer-assignee">
                      <div className="idea-card-avatar" style={{ width: 26, height: 26, fontSize: '0.6rem' }}>
                        {a.username.slice(0, 2).toUpperCase()}
                      </div>
                      <span>{a.username}</span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Sub-tasks */}
            <div className="drawer-section">
              <h4 className="drawer-section-title">Sub-tasks ({task.subtasks.length})</h4>
              <div className="drawer-subtasks">
                {task.subtasks.map((st) => (
                  <label key={st.id} className="drawer-subtask-item">
                    <input type="checkbox" checked={st.is_done} readOnly className="drawer-checkbox" />
                    <span className={st.is_done ? 'drawer-subtask-done' : ''}>{st.title}</span>
                  </label>
                ))}
              </div>
              <div className="drawer-add-row">
                <input
                  type="text" className="form-input" placeholder="Add sub-task..."
                  value={newSubtask} onChange={(e) => setNewSubtask(e.target.value)}
                  onKeyDown={(e) => e.key === 'Enter' && handleAddSubtask()}
                  style={{ flex: 1, fontSize: '0.85rem', padding: '6px 10px' }}
                />
                <button className="btn btn-sm btn-primary" onClick={handleAddSubtask}
                  disabled={submitting === 'subtask'}>+</button>
              </div>
            </div>

            {/* Effort Logs */}
            <div className="drawer-section">
              <h4 className="drawer-section-title">Effort Log</h4>
              {task.effort_logs.length > 0 && (
                <div className="drawer-effort-table">
                  <div className="drawer-effort-header">
                    <span>Date</span><span>Hours</span><span>By</span><span>Notes</span>
                  </div>
                  {task.effort_logs.map((log) => (
                    <div key={log.id} className="drawer-effort-row">
                      <span>{log.date}</span>
                      <span>{log.hours}h</span>
                      <span>{log.username}</span>
                      <span className="drawer-effort-notes">{log.notes || '—'}</span>
                    </div>
                  ))}
                </div>
              )}
              <div className="drawer-effort-form">
                <input type="date" className="form-input" value={effortDate}
                  onChange={(e) => setEffortDate(e.target.value)}
                  style={{ fontSize: '0.8rem', padding: '6px 8px' }} />
                <input type="number" className="form-input" placeholder="Hours" step="0.25" min="0.01"
                  value={effortHours} onChange={(e) => setEffortHours(e.target.value)}
                  style={{ width: 70, fontSize: '0.8rem', padding: '6px 8px' }} />
                <input type="text" className="form-input" placeholder="Notes"
                  value={effortNotes} onChange={(e) => setEffortNotes(e.target.value)}
                  style={{ flex: 1, fontSize: '0.8rem', padding: '6px 8px' }} />
                <button className="btn btn-sm btn-primary" onClick={handleLogEffort}
                  disabled={submitting === 'effort'}>Log</button>
              </div>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default TaskDetailDrawer;
