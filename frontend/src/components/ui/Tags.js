import React from 'react';
import { Star } from 'lucide-react';

export function StarRating({ rating, size = 14 }) {
  return (
    <div className="flex items-center gap-0.5" data-testid="star-rating">
      {[1, 2, 3, 4, 5].map((i) => (
        <Star
          key={i}
          size={size}
          strokeWidth={0}
          fill={i <= rating ? '#FFCC00' : '#E5E5E5'}
        />
      ))}
    </div>
  );
}

export function UrgencyTag({ urgency }) {
  const cls = urgency === 'high' ? 'tag-urgent' : urgency === 'medium' ? 'tag-medium' : 'tag-low';
  const label = urgency === 'high' ? 'Acil' : urgency === 'medium' ? 'Orta' : 'Düşük';
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium ${cls}`} data-testid="urgency-tag">
      {label}
    </span>
  );
}

export function SentimentTag({ sentiment }) {
  const map = {
    positive: { cls: 'sentiment-positive', label: 'Olumlu' },
    neutral: { cls: 'sentiment-neutral', label: 'Nötr' },
    complaint: { cls: 'sentiment-complaint', label: 'Şikayet' },
    urgent: { cls: 'sentiment-urgent', label: 'Acil' },
  };
  const { cls, label } = map[sentiment] || map.neutral;
  return (
    <span className={`inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium ${cls}`} data-testid="sentiment-tag">
      {label}
    </span>
  );
}

export function ReplyBadge({ hasReply }) {
  return hasReply ? (
    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#F0FFF4] text-[#22863A] border border-[#C6F6D5]" data-testid="reply-badge">
      Yanıtlandı
    </span>
  ) : (
    <span className="inline-flex items-center px-2 py-0.5 rounded-full text-[11px] font-medium bg-[#FFF8E6] text-[#B45309] border border-[#FFE4AA]" data-testid="no-reply-badge">
      Yanıt bekliyor
    </span>
  );
}

export function timeAgo(dateStr) {
  if (!dateStr) return '';
  const now = new Date();
  const d = new Date(dateStr);
  const diff = Math.floor((now - d) / 1000);
  if (diff < 60) return 'Az önce';
  if (diff < 3600) return `${Math.floor(diff / 60)} dk önce`;
  if (diff < 86400) return `${Math.floor(diff / 3600)} saat önce`;
  if (diff < 604800) return `${Math.floor(diff / 86400)} gün önce`;
  return d.toLocaleDateString('tr-TR');
}
