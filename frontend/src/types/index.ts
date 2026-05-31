/**
 * IdeaForge TypeScript Types
 *
 * These interfaces match EXACTLY what the Django backend sends/expects.
 * The shapes come from the backend serializers we inspected.
 */

// ─── User & Auth ─────────────────────────────────────────────

/** Matches UserSerializer output from accounts/serializers.py */
export interface User {
  id: string;           // UUID
  username: string;
  email: string;
  bio: string | null;
  avatar_url: string | null;
  is_active: boolean;
  is_admin: boolean;
  role: 'Student' | 'Mentor' | 'Admin';
  skills: Skill[];
  created_at: string;   // ISO datetime
  updated_at: string;
}

export interface Skill {
  id: string;
  name: string;
  domain: string;
}

/** What POST /api/v1/auth/login returns inside data */
export interface LoginResponse {
  access: string;
  refresh: string;
  user: User;
}

/** What POST /api/v1/auth/refresh returns inside data */
export interface RefreshResponse {
  access: string;
}

/** What POST /api/v1/auth/register expects */
export interface RegisterPayload {
  username: string;
  email: string;
  password: string;
  password_confirm: string;
  bio?: string;
}

// ─── API Envelope ────────────────────────────────────────────

/**
 * Every API response is wrapped in this envelope.
 * Matches the spec: { status, data, errors, meta }
 */
export interface ApiEnvelope<T = any> {
  status: 'success' | 'error';
  data: T | null;
  errors: ApiError[] | null;
  meta: ApiMeta | null;
}

export interface ApiError {
  field: string;
  message: string;
}

export interface ApiMeta {
  page?: number;
  total?: number;
  pageSize?: number;
  [key: string]: any;
}

// ─── Ideas ───────────────────────────────────────────────────

export type IdeaVisibility = 'Public' | 'Institution' | 'Private';
export type IdeaStatus = 'Draft' | 'Submitted' | 'UnderReview' | 'Active' | 'Completed' | 'Archived';

export interface IdeaTag {
  id: string;
  name: string;
}

export interface Idea {
  id: string;
  author: User;
  title: string;
  description: string;
  visibility: IdeaVisibility;
  status: IdeaStatus;
  tags: IdeaTag[];
  endorsement_count: number;
  team_count: number;
  created_at: string;
  updated_at: string;
}

// ─── Teams ───────────────────────────────────────────────────

export type MembershipRole = 'Leader' | 'Member';
export type MembershipStatus = 'Active' | 'Left' | 'Removed';

export interface Team {
  id: string;
  idea_id: string;
  name: string;
  description: string;
  is_open: boolean;
  required_skills: Skill[];
  members: Membership[];
  created_at: string;
}

export interface Membership {
  id: string;
  user: User;
  role: MembershipRole;
  status: MembershipStatus;
  joined_at: string;
}

export interface JoinRequest {
  id: string;
  team: string;
  user: User;
  status: 'Pending' | 'Approved' | 'Rejected';
  message: string;
  created_at: string;
}

// ─── Plans & Phases ──────────────────────────────────────────

export type PlanStatus = 'Draft' | 'Active' | 'Paused' | 'Completed' | 'Cancelled';
export type PhaseStatus = 'NotStarted' | 'InProgress' | 'Completed';

export interface Plan {
  id: string;
  idea_id: string;
  title: string;
  status: PlanStatus;
  start_date: string | null;
  end_date: string | null;
  phases: Phase[];
  progress: number;
}

export interface Phase {
  id: string;
  plan_id: string;
  name: string;
  sequence_no: number;
  start_date: string | null;
  end_date: string | null;
  status: PhaseStatus;
  tasks: Task[];
}

// ─── Tasks ───────────────────────────────────────────────────

export type TaskType = 'Development' | 'Research' | 'Design' | 'Testing' | 'Management' | 'Other';
export type TaskPriority = 'Low' | 'Medium' | 'High' | 'Critical';
export type TaskStatus = 'Backlog' | 'InProgress' | 'InReview' | 'Done' | 'Blocked';

export interface Task {
  id: string;
  phase_id: string;
  title: string;
  description: string;
  type: TaskType;
  priority: TaskPriority;
  status: TaskStatus;
  estimated_effort: number | null;
  actual_effort: number | null;
  due_date: string | null;
  assignees: User[];
  sub_tasks: Task[];
  parent_task_id: string | null;
}

export interface EffortLog {
  id: string;
  task_id: string;
  user: User;
  hours: number;
  notes: string;
  logged_at: string;
}

// ─── Problems & Solutions ────────────────────────────────────

export type ProblemType = 'Technical' | 'Resource' | 'Schedule' | 'Interpersonal' | 'External';
export type ProblemSeverity = 'Low' | 'Medium' | 'High' | 'Critical';
export type ProblemStatus = 'Open' | 'InProgress' | 'Resolved' | 'Closed';

export interface Problem {
  id: string;
  reporter: User;
  task_id: string | null;
  phase_id: string | null;
  plan_id: string | null;
  title: string;
  description: string;
  type: ProblemType;
  severity: ProblemSeverity;
  status: ProblemStatus;
  proposals: SolutionProposal[];
  created_at: string;
}

export type ProposalStatus = 'Pending' | 'Accepted' | 'Rejected';

export interface SolutionProposal {
  id: string;
  problem_id: string;
  proposer: User;
  description: string;
  status: ProposalStatus;
  proposed_at: string;
}

// ─── Notifications ───────────────────────────────────────────

export interface Notification {
  id: string;
  message: string;
  is_read: boolean;
  event_type: string;
  created_at: string;
}
