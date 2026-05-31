import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import apiClient from '../api/client';
import { useAuth } from '../store/AuthContext';

interface Tag {
  id: string;
  name: string;
}

const CreateIdeaPage: React.FC = () => {
  const navigate = useNavigate();
  const { user } = useAuth();
  
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [visibility, setVisibility] = useState('Public');
  
  const [availableTags, setAvailableTags] = useState<Tag[]>([]);
  const [selectedTagIds, setSelectedTagIds] = useState<string[]>([]);
  
  const [loading, setLoading] = useState(false);
  const [fetchingTags, setFetchingTags] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const fetchTags = async () => {
      try {
        const res = await apiClient.get('tags');
        if (res.data.status === 'success') {
          setAvailableTags(res.data.data);
        }
      } catch (err) {
        console.error('Failed to fetch tags', err);
      } finally {
        setFetchingTags(false);
      }
    };
    fetchTags();
  }, []);

  const handleTagToggle = (tagId: string) => {
    setSelectedTagIds(prev => 
      prev.includes(tagId) 
        ? prev.filter(id => id !== tagId)
        : [...prev, tagId]
    );
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!title.trim() || !description.trim()) {
      setError('Title and description are required.');
      return;
    }

    setLoading(true);
    setError('');

    try {
      const res = await apiClient.post('ideas', {
        title,
        description,
        visibility,
        tag_ids: selectedTagIds
      });

      if (res.data.status === 'success') {
        const newIdea = res.data.data;
        navigate(`/ideas/${newIdea.id}`);
      } else {
        setError(res.data.errors?.[0]?.message || 'Failed to create idea');
      }
    } catch (err: any) {
      setError(err.response?.data?.errors?.[0]?.message || 'Failed to create idea');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="page-container" style={{ maxWidth: 800 }}>
      <div className="plan-header" style={{ marginBottom: '2rem' }}>
        <div>
          <h1 className="page-title" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
            <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="var(--primary)" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="m12 3-1.912 5.813a2 2 0 0 1-1.275 1.275L3 12l5.813 1.912a2 2 0 0 1 1.275 1.275L12 21l1.912-5.813a2 2 0 0 1 1.275-1.275L21 12l-5.813-1.912a2 2 0 0 1-1.275-1.275L12 3Z"/><path d="M5 3v4"/><path d="M19 17v4"/><path d="M3 5h4"/><path d="M17 19h4"/></svg>
            Create a New Idea
          </h1>
          <p className="page-subtitle">Share your vision with the community</p>
        </div>
      </div>

      <form onSubmit={handleSubmit} className="card" style={{ padding: '2rem' }}>
        {error && (
          <div className="auth-error" style={{ marginBottom: '1.5rem' }}>
            <span>{error}</span>
          </div>
        )}

        <div style={{ marginBottom: '1.5rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 600 }}>Title</label>
          <input
            className="form-input"
            type="text"
            placeholder="Give your idea a clear, concise name"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            disabled={loading}
            autoFocus
          />
        </div>

        <div style={{ marginBottom: '1.5rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 600 }}>Description</label>
          <textarea
            className="form-input"
            placeholder="Explain the problem you're solving and your proposed solution..."
            value={description}
            onChange={(e) => setDescription(e.target.value)}
            disabled={loading}
            style={{ minHeight: '150px', resize: 'vertical' }}
          />
        </div>

        <div style={{ marginBottom: '1.5rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 600 }}>Visibility</label>
          <select 
            className="form-input"
            value={visibility}
            onChange={(e) => setVisibility(e.target.value)}
            disabled={loading}
            style={{ backgroundColor: 'var(--surface-color)', cursor: 'pointer' }}
          >
            <option value="Public">Public (Visible to everyone)</option>
            <option value="Institution">Institution (Visible only to your organization)</option>
            <option value="Private">Private (Visible only to you and your teams)</option>
          </select>
        </div>

        <div style={{ marginBottom: '2rem' }}>
          <label style={{ display: 'block', marginBottom: '0.5rem', fontWeight: 600 }}>Tags</label>
          {fetchingTags ? (
            <p style={{ color: 'var(--text-muted)' }}>Loading tags...</p>
          ) : availableTags.length === 0 ? (
            <p style={{ color: 'var(--text-muted)' }}>No tags available.</p>
          ) : (
            <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
              {availableTags.map(tag => {
                const isSelected = selectedTagIds.includes(tag.id);
                return (
                  <button
                    key={tag.id}
                    type="button"
                    onClick={() => handleTagToggle(tag.id)}
                    className="idea-tag"
                    style={{ 
                      background: isSelected ? 'var(--primary)' : 'var(--bg-modifier-hover)',
                      color: isSelected ? '#fff' : 'var(--text-secondary)',
                      border: 'none',
                      cursor: 'pointer',
                      fontSize: '0.8rem',
                      transition: 'all 0.2s ease'
                    }}
                  >
                    {tag.name}
                  </button>
                );
              })}
            </div>
          )}
        </div>

        <div style={{ display: 'flex', justifyContent: 'flex-end', gap: '1rem', marginTop: '2rem', borderTop: '1px solid var(--border-color)', paddingTop: '1.5rem' }}>
          <button 
            type="button" 
            className="btn btn-ghost" 
            onClick={() => navigate(-1)}
            disabled={loading}
          >
            Cancel
          </button>
          <button 
            type="submit" 
            className="btn btn-primary"
            disabled={loading || !title.trim() || !description.trim()}
          >
            {loading ? 'Creating...' : 'Create Idea'}
          </button>
        </div>
      </form>
    </div>
  );
};

export default CreateIdeaPage;
