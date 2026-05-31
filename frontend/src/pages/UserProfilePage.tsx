import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../api/client';
import { useAuth } from '../store/AuthContext';
import IdeaCard from '../components/IdeaCard';

interface Idea {
  id: string;
  title: string;
  description: string;
  status: string;
  visibility: string;
  endorsement_count: number;
  author: string;
  author_username: string;
  created_at: string;
  updated_at: string;
  tags: { id: string; name: string }[];
}

interface Team {
  id: string;
  name: string;
  idea_title: string;
  active_member_count: number;
  is_open: boolean;
}

const UserProfilePage: React.FC = () => {
  const { user } = useAuth();
  const navigate = useNavigate();

  const [ideas, setIdeas] = useState<Idea[]>([]);
  const [teams, setTeams] = useState<Team[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchData = useCallback(async () => {
    if (!user) return;
    try {
      setLoading(true);
      const [ideasRes, teamsRes] = await Promise.all([
        apiClient.get(`ideas?author_id=${user.id}`),
        apiClient.get(`users/teams`)
      ]);

      if (ideasRes.data.status === 'success') {
        setIdeas(ideasRes.data.data);
      }
      if (teamsRes.data.status === 'success') {
        setTeams(teamsRes.data.data);
      }
    } catch (err) {
      console.error('Failed to load profile data', err);
    } finally {
      setLoading(false);
    }
  }, [user]);

  useEffect(() => {
    fetchData();
  }, [fetchData]);

  if (!user) {
    return <div className="page-container">Please log in to view your profile.</div>;
  }

  return (
    <div className="page-container">
      {/* Profile Header */}
      <div className="card" style={{ marginBottom: '2rem', display: 'flex', gap: '2rem', alignItems: 'center' }}>
        <div 
          className="idea-card-avatar" 
          style={{ width: 100, height: 100, fontSize: '2.5rem', flexShrink: 0 }}
        >
          {user.username.slice(0, 2).toUpperCase()}
        </div>
        <div style={{ flex: 1 }}>
          <h1 style={{ margin: '0 0 0.5rem 0' }}>{user.username}</h1>
          <p style={{ margin: '0 0 1rem 0', color: 'var(--text-secondary)' }}>{user.email}</p>
          <span className="badge badge-primary">{user.role}</span>
          {user.bio && (
            <p style={{ marginTop: '1rem' }}>{user.bio}</p>
          )}
        </div>
      </div>

      <div className="grid">
        {/* Left Column: Ideas */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          <h2>My Ideas ({ideas.length})</h2>
          {loading ? (
            <p>Loading ideas...</p>
          ) : ideas.length === 0 ? (
            <div className="empty-state">
              <p>You haven't posted any ideas yet.</p>
              <button 
                className="btn btn-primary" 
                style={{ marginTop: '1rem' }}
                onClick={() => navigate('/ideas/new')}
              >
                Post an Idea
              </button>
            </div>
          ) : (
            ideas.map((idea) => (
              <IdeaCard 
                key={idea.id} 
                idea={idea} 
                onEndorse={async () => {}} 
                currentUserId={user.id} 
              />
            ))
          )}
        </div>

        {/* Right Column: Teams & Projects */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          <h2>Joined Teams & Projects ({teams.length})</h2>
          {loading ? (
            <p>Loading teams...</p>
          ) : teams.length === 0 ? (
            <div className="empty-state">
              <p>You haven't joined any teams yet.</p>
            </div>
          ) : (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
              {teams.map((team) => (
                <div 
                  key={team.id} 
                  className="card" 
                  onClick={() => navigate(`/teams/${team.id}`)}
                  style={{ cursor: 'pointer', display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}
                >
                  <div>
                    <h3 style={{ margin: '0 0 0.25rem 0', display: 'flex', alignItems: 'center', gap: '0.4rem' }}>
                      <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M22 21v-2a4 4 0 0 0-3-3.87"/><path d="M16 3.13a4 4 0 0 1 0 7.75"/></svg>
                      {team.name}
                    </h3>
                    <p style={{ margin: 0, fontSize: '0.875rem', color: 'var(--text-secondary)' }}>
                      Project: {team.idea_title}
                    </p>
                  </div>
                  <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                    <span className="badge badge-neutral">{team.active_member_count} members</span>
                  </div>
                </div>
              ))}
            </div>
          )}

          {/* Skills Section */}
          {user.skills && user.skills.length > 0 && (
            <div className="card" style={{ marginTop: '1rem' }}>
              <h3 style={{ marginTop: 0 }}>My Skills</h3>
              <div className="idea-card-tags">
                {user.skills.map(skill => (
                  <span key={skill.id} className="idea-tag">{skill.name}</span>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};

export default UserProfilePage;
