/**
 * IdeaFeedPage — Home page showing a grid of idea cards.
 *
 * FEATURES:
 * - Card grid layout (3 columns desktop, 2 tablet, 1 mobile)
 * - Filter bar: status dropdown, sort dropdown
 * - Search bar: full-text search via GET /api/v1/ideas?search=...
 * - Pagination: "Load More" button
 * - Quick-endorse from the card (POST /api/v1/ideas/{id}/endorse)
 *
 * API CALLS:
 * - GET /api/v1/ideas?status=X&ordering=Y&search=Z&page=1&page_size=12
 * - POST /api/v1/ideas/{id}/endorse
 */

import React, { useState, useEffect, useCallback } from 'react';
import apiClient from '../api/client';
import { useAuth } from '../store/AuthContext';
import IdeaCard from '../components/IdeaCard';

interface IdeaData {
  id: string;
  title: string;
  description: string;
  visibility: string;
  status: string;
  author: string;
  author_username: string;
  endorsement_count: number;
  tags: { id: string; name: string }[];
  created_at: string;
  updated_at: string;
}

const PAGE_SIZE = 12;

const IdeaFeedPage: React.FC = () => {
  const { user } = useAuth();

  // Data state
  const [ideas, setIdeas] = useState<IdeaData[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);

  // Filter state
  const [search, setSearch] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [ordering, setOrdering] = useState('-created_at');

  // UI state
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [loadingMore, setLoadingMore] = useState(false);

  // ─── Fetch ideas from API ─────────────────────────────────
  const fetchIdeas = useCallback(async (pageNum: number, append: boolean = false) => {
    try {
      if (append) {
        setLoadingMore(true);
      } else {
        setLoading(true);
      }
      setError('');

      const params: Record<string, string> = {
        page: String(pageNum),
        page_size: String(PAGE_SIZE),
        ordering,
      };
      if (search.trim()) params.search = search.trim();
      if (statusFilter) params.status = statusFilter;

      const response = await apiClient.get('ideas', { params });
      const data = response.data;

      if (data.status === 'success') {
        if (append) {
          setIdeas((prev) => [...prev, ...data.data]);
        } else {
          setIdeas(data.data || []);
        }
        setTotal(data.meta?.total || 0);
      }
    } catch (err: any) {
      setError('Failed to load ideas. Please try again.');
    } finally {
      setLoading(false);
      setLoadingMore(false);
    }
  }, [search, statusFilter, ordering]);

  // Fetch on mount and when filters change
  useEffect(() => {
    setPage(1);
    fetchIdeas(1, false);
  }, [fetchIdeas]);

  // ─── Load more ────────────────────────────────────────────
  const handleLoadMore = () => {
    const nextPage = page + 1;
    setPage(nextPage);
    fetchIdeas(nextPage, true);
  };

  // ─── Search with debounce on Enter ────────────────────────
  const handleSearchKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter') {
      setPage(1);
      fetchIdeas(1, false);
    }
  };

  // ─── Endorse an idea ─────────────────────────────────────
  const handleEndorse = async (ideaId: string) => {
    try {
      await apiClient.post(`ideas/${ideaId}/endorse`);
      // Update the endorsement count locally
      setIdeas((prev) =>
        prev.map((idea) =>
          idea.id === ideaId
            ? { ...idea, endorsement_count: idea.endorsement_count + 1 }
            : idea
        )
      );
    } catch (err: any) {
      const msg = err.response?.data?.errors?.[0]?.message || 'Failed to endorse';
      alert(msg);
    }
  };

  const hasMore = ideas.length < total;

  return (
    <div className="page-container">
      {/* Page header */}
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
          background: 'rgba(59, 130, 246, 0.1)', /* var(--primary) with 10% opacity */
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center',
          color: 'var(--primary)',
          flexShrink: 0
        }}>
          <svg width="28" height="28" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round"><path d="M9 18h6"/><path d="M10 22h4"/><path d="M15.09 14c.18-.98.65-1.74 1.41-2.5A4.65 4.65 0 0 0 18 8 6 6 0 0 0 6 8c0 1.45.62 2.84 1.5 3.5.76.76 1.23 1.52 1.41 2.5"/></svg>
        </div>
        <div>
          <h1 className="page-title" style={{ marginBottom: '0.25rem', fontSize: '1.75rem', fontWeight: 700, letterSpacing: '-0.02em' }}>
            Idea Feed
          </h1>
          <p className="page-subtitle" style={{ margin: 0, color: 'var(--text-secondary)', fontSize: '1rem' }}>
            Discover and endorse innovative ideas from your peers
          </p>
        </div>
      </div>

      {/* Filter bar */}
      <div className="feed-filters" id="idea-filters">
        {/* Search */}
        <div className="feed-search-wrapper">
          <svg className="feed-search-icon" viewBox="0 0 20 20" fill="currentColor" width="18" height="18">
            <path fillRule="evenodd" d="M8 4a4 4 0 100 8 4 4 0 000-8zM2 8a6 6 0 1110.89 3.476l4.817 4.817a1 1 0 01-1.414 1.414l-4.816-4.816A6 6 0 012 8z" clipRule="evenodd" />
          </svg>
          <input
            id="idea-search-input"
            type="text"
            className="feed-search"
            placeholder="Search ideas..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={handleSearchKeyDown}
          />
        </div>

        {/* Status filter */}
        <select
          id="status-filter"
          className="form-select feed-select"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
        >
          <option value="">All Statuses</option>
          <option value="Draft">Draft</option>
          <option value="Submitted">Submitted</option>
          <option value="UnderReview">Under Review</option>
          <option value="Active">Active</option>
          <option value="Completed">Completed</option>
          <option value="Archived">Archived</option>
        </select>

        {/* Sort */}
        <select
          id="sort-filter"
          className="form-select feed-select"
          value={ordering}
          onChange={(e) => setOrdering(e.target.value)}
        >
          <option value="-created_at">Newest First</option>
          <option value="created_at">Oldest First</option>
          <option value="-endorsements">Most Endorsed</option>
          <option value="endorsements">Least Endorsed</option>
        </select>
      </div>

      {/* Results count */}
      {!loading && (
        <p className="feed-count">{total} idea{total !== 1 ? 's' : ''} found</p>
      )}

      {/* Error state */}
      {error && (
        <div className="auth-error" style={{ maxWidth: 600 }}>
          <span>{error}</span>
        </div>
      )}

      {/* Loading state */}
      {loading && (
        <div className="feed-loading">
          <div className="spinner" />
          <p>Loading ideas...</p>
        </div>
      )}

      {/* Ideas grid */}
      {!loading && ideas.length > 0 && (
        <div className="idea-grid" id="idea-grid">
          {ideas.map((idea) => (
            <IdeaCard
              key={idea.id}
              idea={idea}
              onEndorse={handleEndorse}
              currentUserId={user?.id}
            />
          ))}
        </div>
      )}

      {/* Empty state */}
      {!loading && ideas.length === 0 && !error && (
        <div className="empty-state">
          <div className="empty-state-icon">💡</div>
          <p className="empty-state-title">No ideas found</p>
          <p className="empty-state-text">
            {search || statusFilter
              ? 'Try adjusting your filters or search terms.'
              : 'Be the first to share an innovative idea!'}
          </p>
        </div>
      )}

      {/* Load more button */}
      {!loading && hasMore && (
        <div className="feed-load-more">
          <button
            className="btn btn-secondary"
            onClick={handleLoadMore}
            disabled={loadingMore}
            id="load-more-button"
          >
            {loadingMore ? (
              <span className="btn-loading">
                <span className="spinner spinner-sm" />
                Loading...
              </span>
            ) : (
              `Load More (${ideas.length} of ${total})`
            )}
          </button>
        </div>
      )}
    </div>
  );
};

export default IdeaFeedPage;
