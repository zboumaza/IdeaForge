/**
 * IdeaCard — Displays a single idea in the feed grid.
 *
 * WHAT IT SHOWS (from the IdeaListSerializer response):
 * - Title (bold, clickable)
 * - Author username with avatar circle
 * - Tag chips (colored pills)
 * - Endorsement count with heart icon
 * - Status badge
 * - Quick-endorse button (POST /api/v1/ideas/{id}/endorse)
 * - Click card → navigate to /ideas/:id
 *
 * PROPS:
 * - idea: the idea data from the API
 * - onEndorse: callback when the endorse button is clicked
 */

import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';

// Interface matching the IdeaListSerializer output
interface IdeaCardData {
  id: string;
  title: string;
  description: string;
  visibility: string;
  status: string;
  author: string;           // UUID
  author_username: string;
  endorsement_count: number;
  tags: { id: string; name: string }[];
  created_at: string;
  updated_at: string;
}

interface IdeaCardProps {
  idea: IdeaCardData;
  onEndorse: (ideaId: string) => Promise<void>;
  currentUserId?: string;
}

// Map status to top border color
const STATUS_BORDER_COLOR: Record<string, string> = {
  Draft: '#97A0AF',
  Submitted: '#FF991F',
  UnderReview: '#0065FF',
  Active: '#00875A',
  Completed: '#5E6C84',
  Archived: '#DFE1E6',
};

// Map status to badge CSS class
const STATUS_CLASS: Record<string, string> = {
  Draft: 'badge-draft',
  Submitted: 'badge-submitted',
  UnderReview: 'badge-underreview',
  Active: 'badge-active',
  Completed: 'badge-completed',
  Archived: 'badge-archived',
};

const IdeaCard: React.FC<IdeaCardProps> = ({ idea, onEndorse, currentUserId }) => {
  const navigate = useNavigate();
  const [endorsing, setEndorsing] = useState(false);

  const handleEndorse = async (e: React.MouseEvent) => {
    e.stopPropagation(); // Don't navigate when clicking endorse
    if (endorsing) return;
    setEndorsing(true);
    try {
      await onEndorse(idea.id);
    } catch {
      // Error handled by parent
    } finally {
      setEndorsing(false);
    }
  };

  const handleCardClick = () => {
    navigate(`/ideas/${idea.id}`);
  };

  // Get initials from username
  const initials = idea.author_username?.slice(0, 2).toUpperCase() || '??';

  // Format relative time
  const timeAgo = getTimeAgo(idea.created_at);

  // Truncate description for card preview
  const preview =
    idea.description.length > 140
      ? idea.description.substring(0, 140) + '...'
      : idea.description;

  return (
    <div 
      className="idea-card card card-clickable" 
      onClick={handleCardClick} 
      id={`idea-card-${idea.id}`}
      style={{ borderTop: `3px solid ${STATUS_BORDER_COLOR[idea.status] || '#DFE1E6'}` }}
    >
      {/* Header: author + status */}
      <div className="idea-card-header">
        <div className="idea-card-author">
          <div className="idea-card-avatar">{initials}</div>
          <div>
            <span className="idea-card-author-name">{idea.author_username}</span>
            <span className="idea-card-time">{timeAgo}</span>
          </div>
        </div>
        <span className={`badge ${STATUS_CLASS[idea.status] || 'badge-neutral'}`}>
          {idea.status}
        </span>
      </div>

      {/* Title */}
      <h3 className="idea-card-title">{idea.title}</h3>

      {/* Description preview */}
      <p className="idea-card-desc">{preview}</p>

      {/* Tags */}
      {idea.tags.length > 0 && (
        <div className="idea-card-tags">
          {idea.tags.map((tag) => {
            return (
              <span
                key={tag.id}
                className="idea-tag badge badge-neutral"
              >
                {tag.name}
              </span>
            );
          })}
        </div>
      )}

      {/* Footer: endorsements + endorse button */}
      <div className="idea-card-footer">
        <div className="idea-card-stats">
          <span className="idea-card-endorsements">
            👍 {idea.endorsement_count} endorsement{idea.endorsement_count !== 1 ? 's' : ''}
          </span>
        </div>

        {/* Don't show endorse button for own ideas */}
        {idea.author !== currentUserId && (
          <button
            className="btn btn-sm btn-secondary"
            onClick={handleEndorse}
            disabled={endorsing}
            id={`endorse-btn-${idea.id}`}
          >
            {endorsing ? '...' : 'Endorse'}
          </button>
        )}
      </div>
    </div>
  );
};

/** Simple relative time formatter */
function getTimeAgo(dateStr: string): string {
  const date = new Date(dateStr);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  if (diffMins < 1) return 'just now';
  if (diffMins < 60) return `${diffMins}m ago`;
  const diffHours = Math.floor(diffMins / 60);
  if (diffHours < 24) return `${diffHours}h ago`;
  const diffDays = Math.floor(diffHours / 24);
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString();
}

export default IdeaCard;
