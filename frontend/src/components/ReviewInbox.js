import React, { useState, useEffect, useCallback } from 'react';
import { useNavigate } from 'react-router-dom';
import api from '../api';
import BottomNav from './BottomNav';
import { StarRating, UrgencyTag, ReplyBadge, timeAgo } from './ui/Tags';
import { Search, SlidersHorizontal, MessageSquare, AlertTriangle, TrendingDown, Clock } from 'lucide-react';

const FILTERS = [
  { key: 'all', label: 'Tümü', icon: MessageSquare },
  { key: 'unanswered', label: 'Yanıtsız', icon: AlertTriangle },
  { key: 'low_rating', label: 'Düşük Puan', icon: TrendingDown },
  { key: 'recent', label: 'Son 7 Gün', icon: Clock },
];

export default function ReviewInbox() {
  const navigate = useNavigate();
  const [reviews, setReviews] = useState([]);
  const [stats, setStats] = useState({});
  const [locations, setLocations] = useState([]);
  const [filter, setFilter] = useState('all');
  const [locationFilter, setLocationFilter] = useState('');
  const [loading, setLoading] = useState(true);
  const [searchQuery, setSearchQuery] = useState('');

  const fetchReviews = useCallback(async () => {
    setLoading(true);
    try {
      const params = { filter };
      if (locationFilter) params.location_id = locationFilter;
      const { data } = await api.get('/reviews', { params });
      setReviews(data.reviews || []);
    } catch (err) {
      console.error('Reviews fetch error:', err);
    } finally {
      setLoading(false);
    }
  }, [filter, locationFilter]);

  const fetchStats = useCallback(async () => {
    try {
      const { data } = await api.get('/stats');
      setStats(data);
    } catch {}
  }, []);

  const fetchLocations = useCallback(async () => {
    try {
      const { data } = await api.get('/google/locations');
      setLocations(data.locations || []);
    } catch {}
  }, []);

  useEffect(() => {
    fetchStats();
    fetchLocations();
  }, [fetchStats, fetchLocations]);

  useEffect(() => {
    fetchReviews();
  }, [fetchReviews]);

  const filtered = searchQuery
    ? reviews.filter(
        (r) =>
          r.reviewer_name?.toLowerCase().includes(searchQuery.toLowerCase()) ||
          r.comment?.toLowerCase().includes(searchQuery.toLowerCase())
      )
    : reviews;

  return (
    <div className="pb-20" data-testid="review-inbox-page">
      {/* Header */}
      <div className="sticky-header">
        <div className="px-5 pt-4 pb-3">
          <div className="flex items-center justify-between mb-3">
            <div>
              <h1 className="font-heading text-xl font-bold tracking-tight text-[#0A0A0A]" data-testid="inbox-title">
                Yorumlar
              </h1>
              <p className="text-xs text-[#525252] mt-0.5">
                {stats.total_reviews || 0} yorum &middot; {stats.unanswered_reviews || 0} yanıtsız
              </p>
            </div>
            {stats.average_rating > 0 && (
              <div className="flex items-center gap-1.5 bg-[#FAFAFA] px-3 py-1.5 rounded-lg border border-[#E5E5E5]" data-testid="average-rating">
                <span className="text-lg font-bold text-[#0A0A0A]">{stats.average_rating}</span>
                <StarRating rating={Math.round(stats.average_rating)} size={12} />
              </div>
            )}
          </div>

          {/* Search */}
          <div className="relative mb-3">
            <Search className="absolute left-3 top-1/2 -translate-y-1/2 text-[#A0A0A0]" size={16} strokeWidth={1.5} />
            <input
              data-testid="search-reviews-input"
              type="text"
              placeholder="Yorumlarda ara..."
              className="input-field pl-9 py-2.5 text-sm"
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
            />
          </div>

          {/* Filters */}
          <div className="flex gap-2 overflow-x-auto pb-1 -mx-1 px-1" data-testid="filter-chips">
            {FILTERS.map((f) => (
              <button
                key={f.key}
                onClick={() => setFilter(f.key)}
                className={`filter-chip ${filter === f.key ? 'active' : ''}`}
                data-testid={`filter-${f.key}`}
              >
                <f.icon size={13} className="mr-1.5" strokeWidth={1.5} />
                {f.label}
              </button>
            ))}
          </div>

          {/* Location filter */}
          {locations.length > 1 && (
            <div className="mt-2">
              <select
                data-testid="location-filter-select"
                className="input-field py-2 text-sm"
                value={locationFilter}
                onChange={(e) => setLocationFilter(e.target.value)}
              >
                <option value="">Tüm Konumlar</option>
                {locations.map((loc) => (
                  <option key={loc._id} value={loc._id}>{loc.title}</option>
                ))}
              </select>
            </div>
          )}
        </div>
      </div>

      {/* Stats Cards */}
      <div className="px-5 py-4">
        <div className="grid grid-cols-3 gap-3">
          <StatCard label="Toplam" value={stats.total_reviews || 0} testId="stat-total" />
          <StatCard label="Yanıtsız" value={stats.unanswered_reviews || 0} highlight testId="stat-unanswered" />
          <StatCard label="Düşük Puan" value={stats.low_rating_reviews || 0} danger testId="stat-low-rating" />
        </div>
      </div>

      {/* Review List */}
      <div data-testid="review-list">
        {loading ? (
          <div className="flex justify-center py-12" data-testid="reviews-loading">
            <div className="w-8 h-8 spinner spinner-dark" />
          </div>
        ) : filtered.length === 0 ? (
          <EmptyState filter={filter} />
        ) : (
          filtered.map((review) => (
            <ReviewItem key={review._id} review={review} onClick={() => navigate(`/review/${review._id}`)} />
          ))
        )}
      </div>

      <BottomNav />
    </div>
  );
}

function StatCard({ label, value, highlight, danger, testId }) {
  return (
    <div
      className={`p-3 rounded-lg border ${
        danger ? 'border-[#FFCCCB] bg-[#FFF8F8]' : highlight ? 'border-[#FFE4AA] bg-[#FFFCF5]' : 'border-[#E5E5E5] bg-white'
      }`}
      data-testid={testId}
    >
      <p className={`text-2xl font-bold font-heading ${danger ? 'text-[#FF3B30]' : highlight ? 'text-[#B45309]' : 'text-[#0A0A0A]'}`}>
        {value}
      </p>
      <p className="text-[11px] text-[#525252] mt-0.5">{label}</p>
    </div>
  );
}

function ReviewItem({ review, onClick }) {
  const isLow = review.star_rating <= 2;
  return (
    <div
      className={`review-item ${isLow ? 'border-l-3 border-l-[#FF3B30]' : ''}`}
      onClick={onClick}
      data-testid={`review-item-${review._id}`}
    >
      <div className="flex items-start justify-between mb-2">
        <div className="flex items-center gap-2">
          <div className={`w-8 h-8 rounded-full flex items-center justify-center text-sm font-semibold ${
            isLow ? 'bg-[#FFF1F0] text-[#FF3B30]' : 'bg-[#F0F4FF] text-[#003BFF]'
          }`}>
            {review.reviewer_name?.charAt(0) || '?'}
          </div>
          <div>
            <p className={`text-sm ${!review.has_reply ? 'font-semibold' : 'font-medium'} text-[#0A0A0A]`}>
              {review.reviewer_name}
            </p>
            <div className="flex items-center gap-1.5 mt-0.5">
              <StarRating rating={review.star_rating} size={11} />
              <span className="text-[11px] text-[#A0A0A0]">{timeAgo(review.review_create_time)}</span>
            </div>
          </div>
        </div>
        <div className="flex items-center gap-1.5">
          {review.urgency_label && <UrgencyTag urgency={review.urgency_label} />}
          <ReplyBadge hasReply={review.has_reply} />
        </div>
      </div>

      <p className="text-sm text-[#525252] leading-relaxed line-clamp-2 ml-10">
        {review.comment || 'Yorum metni yok'}
      </p>

      <div className="flex items-center gap-2 mt-2 ml-10">
        <span className="text-[11px] text-[#A0A0A0] bg-[#FAFAFA] px-2 py-0.5 rounded-md">
          {review.location_title}
        </span>
      </div>
    </div>
  );
}

function EmptyState({ filter }) {
  const messages = {
    all: 'Henüz yorum bulunmuyor',
    unanswered: 'Yanıtsız yorum yok, harika!',
    low_rating: 'Düşük puanlı yorum bulunmuyor',
    recent: 'Son 7 günde yorum yok',
  };
  return (
    <div className="text-center py-16 px-6" data-testid="empty-state">
      <div className="w-16 h-16 bg-[#F0F4FF] rounded-2xl flex items-center justify-center mx-auto mb-4">
        <MessageSquare size={28} className="text-[#003BFF]" strokeWidth={1.5} />
      </div>
      <p className="text-[#0A0A0A] font-medium mb-1">{messages[filter] || messages.all}</p>
      <p className="text-sm text-[#A0A0A0]">Yeni yorumlar geldiğinde burada görüntülenecek</p>
    </div>
  );
}
