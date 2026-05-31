/**
 * PlanBoardPage — Kanban board view for a plan's phases and tasks.
 *
 * FEATURES:
 * - Progress bar at top showing plan completion %
 * - Kanban columns (one per phase)
 * - Each column: phase name, date range, status badge
 * - Task cards: title, priority badge, assignee avatars, due date
 * - Click task card → opens TaskDetailDrawer
 * - Drag task between statuses via status buttons
 * - Add Phase button to create kanban columns
 * - Add Task button inside each phase column (leaders only)
 *
 * API CALLS:
 * - GET   /api/v1/plans/{id}             → plan with phases
 * - GET   /api/v1/phases/{id}/tasks      → tasks list (via phase)
 * - PATCH /api/v1/tasks/{id}/status      → change task status
 * - POST  /api/v1/plans/{id}/phases      → create new phase
 * - POST  /api/v1/phases/{id}/tasks      → create new task
 */

import React, { useState, useEffect, useCallback } from 'react';
import { useParams } from 'react-router-dom';
import apiClient from '../api/client';
import { useAuth } from '../store/AuthContext';
import TaskDetailDrawer from '../components/TaskDetailDrawer';

interface PhaseData {
  id: string; name: string; sequence_no: number;
  start_date: string | null; end_date: string | null; status: string;
}
interface PlanData {
  id: string; title: string; status: string;
  idea: string; idea_title: string;
  start_date: string | null; end_date: string | null;
  progress: number; phases: PhaseData[];
}
interface TaskItem {
  id: string; title: string; type: string; priority: string; status: string;
  estimated_effort: string | null; actual_effort: string | null;
  due_date: string | null;
  assignees: { id: string; username: string }[];
  subtask_count: number;
}

const TASK_STATUSES = ['Backlog', 'InProgress', 'InReview', 'Done', 'Blocked'];
const PRIORITY_CLASS: Record<string, string> = {
  Low: 'badge-low', Medium: 'badge-medium', High: 'badge-high', Critical: 'badge-critical',
};
const STATUS_COLORS: Record<string, string> = {
  Backlog: 'var(--gray-500)', InProgress: 'var(--info)',
  InReview: 'var(--warning)', Done: 'var(--success)', Blocked: 'var(--danger)',
};

const PlanBoardPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const { user } = useAuth();

  const [plan, setPlan] = useState<PlanData | null>(null);
  const [tasksByPhase, setTasksByPhase] = useState<Record<string, TaskItem[]>>({});
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [selectedTaskId, setSelectedTaskId] = useState<string | null>(null);
  const [viewMode, setViewMode] = useState<'board' | 'timeline'>('board');

  // FIX 4A: isLeader is now dynamic state
  const [isLeader, setIsLeader] = useState(false);

  // FIX 4B: State for inline task creation
  const [addingTaskToPhase, setAddingTaskToPhase] = useState<string | null>(null);
  const [newTaskTitle, setNewTaskTitle] = useState('');

  // State for adding a new phase
  const [addingPhase, setAddingPhase] = useState(false);
  const [newPhaseName, setNewPhaseName] = useState('');

  // Fetch plan
  const fetchPlan = useCallback(async () => {
    try {
      setLoading(true);
      const res = await apiClient.get(`plans/${id}`);
      if (res.data.status === 'success') {
        const planData = res.data.data;
        setPlan(planData);

        // FIX 4A: Check if current user is a leader of any team for this idea
        try {
          const teamRes = await apiClient.get(`ideas/${planData.idea}/teams`);
          if (teamRes.data.status === 'success') {
            const teams = teamRes.data.data || [];
            const leader = teams.some((team: any) =>
              team.members?.some((m: any) =>
                m.user?.id === user?.id && m.role === 'Leader'
              )
            );
            setIsLeader(leader || user?.is_admin || false);
          }
        } catch { /* silent */ }

        // Fetch tasks for each phase
        const tasksMap: Record<string, TaskItem[]> = {};
        for (const phase of planData.phases) {
          try {
            const taskRes = await apiClient.get(`phases/${phase.id}/tasks`);
            if (taskRes.data.status === 'success') {
              tasksMap[phase.id] = taskRes.data.data || [];
            }
          } catch {
            tasksMap[phase.id] = [];
          }
        }
        setTasksByPhase(tasksMap);
      }
    } catch {
      setError('Failed to load plan.');
    } finally {
      setLoading(false);
    }
  }, [id, user?.id, user?.is_admin]);

  useEffect(() => { fetchPlan(); }, [fetchPlan]);

  // Change task status
  const handleStatusChange = async (taskId: string, newStatus: string) => {
    try {
      await apiClient.patch(`tasks/${taskId}/status`, { status: newStatus });
      await fetchPlan();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Status change failed');
    }
  };

  // FIX 4B: Add Task handlers
  const handleAddTask = (phaseId: string) => {
    setAddingTaskToPhase(phaseId);
    setNewTaskTitle('');
  };

  const handleCreateTask = async (phaseId: string) => {
    if (!newTaskTitle.trim()) return;
    try {
      await apiClient.post(`phases/${phaseId}/tasks`, {
        title: newTaskTitle,
        type: 'Development',
        priority: 'Medium',
        estimated_effort: 1.0
      });
      setAddingTaskToPhase(null);
      setNewTaskTitle('');
      await fetchPlan();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to create task');
    }
  };

  // Add Phase handler
  const handleCreatePhase = async () => {
    if (!newPhaseName.trim()) return;
    try {
      const nextSeq = (plan?.phases?.length || 0) + 1;
      await apiClient.post(`plans/${id}/phases`, {
        name: newPhaseName,
        sequence_no: nextSeq,
      });
      setAddingPhase(false);
      setNewPhaseName('');
      await fetchPlan();
    } catch (err: any) {
      alert(err.response?.data?.errors?.[0]?.message || 'Failed to create phase');
    }
  };

  if (loading) {
    return <div className="feed-loading"><div className="spinner" /><p>Loading plan...</p></div>;
  }
  if (error || !plan) {
    return (
      <div className="page-container">
        <div className="auth-error" style={{ maxWidth: 500 }}><span>{error || 'Plan not found'}</span></div>
      </div>
    );
  }

  return (
    <div className="page-container" style={{ maxWidth: 'none' }}>
      {/* Header */}
      <div className="plan-header">
        <div>
          <h1 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M16 4h2a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2h2"/><rect x="8" y="2" width="8" height="4" rx="1" ry="1"/></svg>
            {plan.title}
          </h1>
          <p className="page-subtitle">{plan.idea_title} • {plan.status}</p>
        </div>
        <div className="plan-header-actions">
          <div className="plan-view-toggle">
            <button
              className={`btn btn-sm ${viewMode === 'board' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => setViewMode('board')}
            >Board</button>
            <button
              className={`btn btn-sm ${viewMode === 'timeline' ? 'btn-primary' : 'btn-ghost'}`}
              onClick={() => setViewMode('timeline')}
            >Timeline</button>
          </div>
        </div>
      </div>

      {/* Progress bar */}
      <div className="plan-progress">
        <div className="plan-progress-header">
          <span className="plan-progress-label">Overall Progress</span>
          <span className="plan-progress-value">{plan.progress}%</span>
        </div>
        <div className="plan-progress-bar">
          <div
            className="plan-progress-fill"
            style={{ width: `${plan.progress}%` }}
          />
        </div>
      </div>

      {/* Board View */}
      {viewMode === 'board' && (
        <>
          {/* Empty state when no phases exist */}
          {plan.phases.length === 0 && !addingPhase && (
            <div className="empty-state" style={{ marginTop: '2rem' }}>
              <div className="empty-state-icon">
                <svg width="48" height="48" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1" strokeLinecap="round" strokeLinejoin="round"><path d="M3 3v18h18"/><path d="M18 17V9"/><path d="M13 17V5"/><path d="M8 17v-3"/></svg>
              </div>
              <p className="empty-state-title">No phases yet</p>
              <p className="empty-state-text">
                Create phases to build your project board. Each phase becomes a column on the kanban board.
              </p>
              {isLeader && (
                <button
                  className="btn btn-primary"
                  onClick={() => setAddingPhase(true)}
                  style={{ marginTop: '1rem' }}
                >+ Add First Phase</button>
              )}
            </div>
          )}

          {/* Add Phase form (shown when addingPhase is true and no phases exist) */}
          {addingPhase && plan.phases.length === 0 && (
            <div className="card" style={{ maxWidth: 400, margin: '2rem auto', padding: '1.5rem' }}>
              <h3 style={{ marginBottom: '1rem' }}>Create New Phase</h3>
              <input
                className="form-input"
                placeholder="Phase name (e.g. Research, Development, Testing...)"
                value={newPhaseName}
                onChange={(e) => setNewPhaseName(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') handleCreatePhase();
                  if (e.key === 'Escape') setAddingPhase(false);
                }}
                autoFocus
              />
              <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.75rem' }}>
                <button className="btn btn-primary btn-sm" onClick={handleCreatePhase}
                  disabled={!newPhaseName.trim()}>
                  Create Phase
                </button>
                <button className="btn btn-ghost btn-sm" onClick={() => setAddingPhase(false)}>
                  Cancel
                </button>
              </div>
            </div>
          )}

          {/* Kanban board (visible when phases exist) */}
          {plan.phases.length > 0 && (
            <div className="kanban-board" id="kanban-board">
              {plan.phases.map((phase) => {
                const tasks = tasksByPhase[phase.id] || [];
                return (
                  <div key={phase.id} className="kanban-column">
                    {/* Column header */}
                    <div className="kanban-column-header">
                      <h3 className="kanban-column-title">{phase.name}</h3>
                      <div className="kanban-column-meta">
                        {phase.start_date && phase.end_date && (
                          <span className="kanban-column-dates">
                            {phase.start_date} → {phase.end_date}
                          </span>
                        )}
                        <span className={`badge badge-sm ${
                          phase.status === 'Completed' ? 'badge-success' :
                          phase.status === 'InProgress' ? 'badge-info' : 'badge-neutral'
                        }`}>{phase.status}</span>
                      </div>
                      <span className="kanban-column-count">{tasks.length} task{tasks.length !== 1 ? 's' : ''}</span>
                    </div>

                    {/* Task cards */}
                    <div className="kanban-cards">
                      {tasks.length === 0 && addingTaskToPhase !== phase.id ? (
                        <div className="kanban-empty">No tasks yet</div>
                      ) : (
                        tasks.map((task) => (
                          <div
                            key={task.id}
                            className="kanban-card"
                            onClick={() => setSelectedTaskId(task.id)}
                            id={`task-card-${task.id}`}
                          >
                            {/* Status indicator */}
                            <div className="kanban-card-status-dot"
                              style={{ background: STATUS_COLORS[task.status] || 'var(--gray-500)' }} />

                            <div className="kanban-card-body">
                              <h4 className="kanban-card-title">{task.title}</h4>

                              <div className="kanban-card-badges">
                                <span className={`badge badge-sm ${PRIORITY_CLASS[task.priority] || ''}`}>
                                  {task.priority}
                                </span>
                                <span className="badge badge-sm badge-neutral">{task.status}</span>
                              </div>

                              <div className="kanban-card-footer">
                                {/* Assignee avatars */}
                                <div className="kanban-card-assignees">
                                  {task.assignees.slice(0, 3).map((a) => (
                                    <div key={a.id} className="kanban-card-assignee-avatar" title={a.username}>
                                      {a.username.slice(0, 1).toUpperCase()}
                                    </div>
                                  ))}
                                  {task.assignees.length > 3 && (
                                    <span className="kanban-card-more">+{task.assignees.length - 3}</span>
                                  )}
                                </div>

                                {task.due_date && (
                                  <span className="kanban-card-due">{task.due_date}</span>
                                )}
                              </div>

                              {/* Quick status buttons */}
                              <div className="kanban-card-actions" onClick={(e) => e.stopPropagation()}>
                                {TASK_STATUSES.filter((s) => s !== task.status).slice(0, 2).map((s) => (
                                  <button
                                    key={s}
                                    className="btn btn-sm btn-ghost"
                                    onClick={() => handleStatusChange(task.id, s)}
                                    style={{ fontSize: '0.7rem', padding: '2px 6px' }}
                                  >→ {s}</button>
                                ))}
                              </div>
                            </div>
                          </div>
                        ))
                      )}

                      {/* Inline task creation form */}
                      {addingTaskToPhase === phase.id && (
                        <div style={{ padding: 8 }}>
                          <input
                            className="form-input"
                            placeholder="Task title..."
                            value={newTaskTitle}
                            onChange={(e) => setNewTaskTitle(e.target.value)}
                            onKeyDown={(e) => {
                              if (e.key === 'Enter') handleCreateTask(phase.id);
                              if (e.key === 'Escape') setAddingTaskToPhase(null);
                            }}
                            autoFocus
                          />
                          <div style={{ display: 'flex', gap: 4, marginTop: 4 }}>
                            <button className="btn btn-sm btn-primary"
                              onClick={() => handleCreateTask(phase.id)}>
                              Add
                            </button>
                            <button className="btn btn-sm btn-ghost"
                              onClick={() => setAddingTaskToPhase(null)}>
                              Cancel
                            </button>
                          </div>
                        </div>
                      )}

                      {/* Add Task button (only visible to leaders) */}
                      {isLeader && addingTaskToPhase !== phase.id && (
                        <button
                          className="btn btn-sm btn-ghost"
                          style={{ width: '100%', marginTop: 8, borderStyle: 'dashed' }}
                          onClick={() => handleAddTask(phase.id)}
                        >+ Add Task</button>
                      )}
                    </div>
                  </div>
                );
              })}

              {/* Add Phase column (always at the end when phases exist) */}
              {isLeader && (
                <div className="kanban-column" style={{ minWidth: 250, opacity: 0.7 }}>
                  {!addingPhase ? (
                    <button
                      className="btn btn-ghost"
                      style={{
                        width: '100%', height: '100%', minHeight: 150,
                        borderStyle: 'dashed', borderWidth: 2, borderColor: 'var(--gray-600)',
                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                        fontSize: '1rem', color: 'var(--text-muted)'
                      }}
                      onClick={() => { setAddingPhase(true); setNewPhaseName(''); }}
                    >+ Add Phase</button>
                  ) : (
                    <div style={{ padding: '1rem' }}>
                      <h4 style={{ marginBottom: '0.5rem', color: 'var(--text-secondary)' }}>New Phase</h4>
                      <input
                        className="form-input"
                        placeholder="Phase name..."
                        value={newPhaseName}
                        onChange={(e) => setNewPhaseName(e.target.value)}
                        onKeyDown={(e) => {
                          if (e.key === 'Enter') handleCreatePhase();
                          if (e.key === 'Escape') setAddingPhase(false);
                        }}
                        autoFocus
                      />
                      <div style={{ display: 'flex', gap: '0.5rem', marginTop: '0.5rem' }}>
                        <button className="btn btn-sm btn-primary" onClick={handleCreatePhase}
                          disabled={!newPhaseName.trim()}>
                          Create
                        </button>
                        <button className="btn btn-sm btn-ghost" onClick={() => setAddingPhase(false)}>
                          Cancel
                        </button>
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          )}
        </>
      )}

      {/* Timeline View (placeholder) */}
      {viewMode === 'timeline' && (
        <div className="empty-state">
          <div className="empty-state-icon">📅</div>
          <p className="empty-state-title">Timeline View</p>
          <p className="empty-state-text">Gantt chart visualization coming soon.</p>
        </div>
      )}

      {/* Task Detail Drawer */}
      <TaskDetailDrawer
        taskId={selectedTaskId}
        onClose={() => { setSelectedTaskId(null); fetchPlan(); }}
        isLeader={isLeader}
      />
    </div>
  );
};

export default PlanBoardPage;
