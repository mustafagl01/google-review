import React, { useState, useEffect, useCallback } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import api from '../api';
import { StarRating, SentimentTag, UrgencyTag, timeAgo } from './ui/Tags';
import { ArrowLeft, Sparkles, Send, Trash2, Pencil, Copy, Check, X } from 'lucide-react';

export default function ReviewDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [review, setReview] = useState(null);
  const [loading, setLoading] = useState(true);
  const [showSheet, setShowSheet] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [suggestions, setSuggestions] = useState([]);
  const [selectedSuggestion, setSelectedSuggestion] = useState(null);
  const [replyText, setReplyText] = useState('');
  const [editMode, setEditMode] = useState(false);
  const [publishing, setPublishing] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const [copied, setCopied] = useState(false);
  const [actionMsg, setActionMsg] = useState('');

  const fetchReview = useCallback(async () => {
    setLoading(true);
    try {
      const { data } = await api.get(`/reviews/${id}`);
      setReview(data);
      if (data.current_reply_text) setReplyText(data.current_reply_text);
      if (data.ai_suggestions?.length) setSuggestions(data.ai_suggestions);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [id]);

  useEffect(() => { fetchReview(); }, [fetchReview]);

  const generateReply = async () => {
    setGenerating(true);
    setShowSheet(true);
    try {
      const { data } = await api.post(`/reviews/${id}/generate-reply`);
      setSuggestions(
        (data.suggestions || []).map((s, i) => ({
          ...s,
          _id: `gen-${i}`,
          generated_text: s.text,
          sentiment: data.sentiment,
          urgency: data.urgency,
          reasoning_short: data.reasoning_short,
        }))
      );
    } catch (err) {
      console.error(err);
    } finally {
      setGenerating(false);
    }
  };

  const selectSuggestion = (s) => {
    setSelectedSuggestion(s._id || s.style);
    setReplyText(s.generated_text || s.text);
  };

  const publishReply = async () => {
    if (!replyText.trim()) return;
    setPublishing(true);
    try {
      await api.put(`/reviews/${id}/reply`, { reply_text: replyText });
      setActionMsg('Cevap yayınlandı!');
      setEditMode(false);
      setShowSheet(false);
      await fetchReview();
      setTimeout(() => setActionMsg(''), 3000);
    } catch (err) {
      setActionMsg('Yayınlama başarısız');
      setTimeout(() => setActionMsg(''), 3000);
    } finally {
      setPublishing(false);
    }
  };

  const deleteReply = async () => {
    setDeleting(true);
    try {
      await api.delete(`/reviews/${id}/reply`);
      setReplyText('');
      setActionMsg('Cevap silindi');
      await fetchReview();
      setTimeout(() => setActionMsg(''), 3000);
    } catch {
      setActionMsg('Silme başarısız');
      setTimeout(() => setActionMsg(''), 3000);
    } finally {
      setDeleting(false);
    }
  };

  const copyReply = () => {
    navigator.clipboard.writeText(replyText);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center min-h-screen" data-testid="review-detail-loading">
        <div className="w-8 h-8 spinner spinner-dark" />
      </div>
    );
  }

  if (!review) {
    return (
      <div className="p-6 text-center" data-testid="review-not-found">
        <p className="text-[#525252]">Yorum bulunamadı</p>
        <button onClick={() => navigate('/')} className="text-[#003BFF] mt-2 text-sm font-medium">
          Geri dön
        </button>
      </div>
    );
  }

  const isLow = review.star_rating <= 2;
  const styleLabels = { short: 'Kısa', professional: 'Profesyonel', empathetic: 'Empatik' };

  return (
    <div className="pb-6" data-testid="review-detail-page">
      {/* Action Message Toast */}
      {actionMsg && (
        <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 bg-[#0A0A0A] text-white px-4 py-2.5 rounded-lg text-sm font-medium animate-fade-in" data-testid="action-toast">
          {actionMsg}
        </div>
      )}

      {/* Header */}
      <div className="sticky-header">
        <div className="flex items-center gap-3 px-4 py-3">
          <button onClick={() => navigate('/')} className="p-1.5 rounded-lg hover:bg-[#F5F5F5] transition-colors" data-testid="back-button">
            <ArrowLeft size={20} strokeWidth={1.5} />
          </button>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-semibold text-[#0A0A0A] truncate">{review.reviewer_name}</p>
            <p className="text-[11px] text-[#A0A0A0]">{review.location_title}</p>
          </div>
          <div className="flex items-center gap-1.5">
            <SentimentTag sentiment={review.sentiment_label} />
            <UrgencyTag urgency={review.urgency_label} />
          </div>
        </div>
      </div>

      {/* Review Content */}
      <div className="px-5 pt-5">
        {/* Reviewer Info */}
        <div className="flex items-center gap-3 mb-4">
          <div className={`w-12 h-12 rounded-full flex items-center justify-center text-lg font-bold ${
            isLow ? 'bg-[#FFF1F0] text-[#FF3B30]' : 'bg-[#F0F4FF] text-[#003BFF]'
          }`}>
            {review.reviewer_name?.charAt(0)}
          </div>
          <div>
            <p className="font-semibold text-[#0A0A0A]" data-testid="reviewer-name">{review.reviewer_name}</p>
            <div className="flex items-center gap-2 mt-0.5">
              <StarRating rating={review.star_rating} size={14} />
              <span className="text-xs text-[#A0A0A0]">{timeAgo(review.review_create_time)}</span>
            </div>
          </div>
        </div>

        {/* Review Text */}
        <div className={`p-4 rounded-lg ${isLow ? 'bg-[#FFF8F8] border border-[#FFCCCB]' : 'bg-[#FAFAFA] border border-[#E5E5E5]'}`}>
          <p className="text-[15px] leading-relaxed text-[#0A0A0A]" data-testid="review-comment">
            {review.comment || 'Yorum metni yok'}
          </p>
        </div>

        {/* Current Reply */}
        {review.has_reply && review.current_reply_text && !editMode && (
          <div className="mt-4 p-4 bg-[#F0FFF4] border border-[#C6F6D5] rounded-lg" data-testid="current-reply">
            <div className="flex items-center justify-between mb-2">
              <p className="text-xs uppercase tracking-[0.15em] font-medium text-[#22863A]">Mevcut Yanıt</p>
              <div className="flex gap-1.5">
                <button onClick={() => { setEditMode(true); setReplyText(review.current_reply_text); }} className="p-1.5 rounded hover:bg-[#E6FFE6] transition-colors" data-testid="edit-reply-button">
                  <Pencil size={14} className="text-[#22863A]" strokeWidth={1.5} />
                </button>
                <button onClick={copyReply} className="p-1.5 rounded hover:bg-[#E6FFE6] transition-colors" data-testid="copy-reply-button">
                  {copied ? <Check size={14} className="text-[#22863A]" /> : <Copy size={14} className="text-[#22863A]" strokeWidth={1.5} />}
                </button>
              </div>
            </div>
            <p className="text-sm text-[#0A0A0A] leading-relaxed">{review.current_reply_text}</p>
          </div>
        )}

        {/* Edit Mode */}
        {editMode && (
          <div className="mt-4" data-testid="edit-reply-section">
            <div className="flex items-center justify-between mb-2">
              <p className="text-xs uppercase tracking-[0.15em] font-medium text-[#525252]">Yanıtı Düzenle</p>
              <button onClick={() => setEditMode(false)} className="p-1 rounded hover:bg-[#F5F5F5]">
                <X size={16} className="text-[#A0A0A0]" />
              </button>
            </div>
            <textarea
              data-testid="reply-textarea"
              className="reply-textarea"
              value={replyText}
              onChange={(e) => setReplyText(e.target.value)}
              placeholder="Yanıtınızı yazın..."
            />
            <div className="flex gap-2 mt-3">
              <button
                onClick={publishReply}
                disabled={publishing || !replyText.trim()}
                className="btn-primary flex items-center justify-center gap-2 flex-1"
                data-testid="publish-reply-button"
              >
                {publishing ? <span className="spinner" /> : <><Send size={16} /> Google'a Gönder</>}
              </button>
            </div>
          </div>
        )}

        {/* Actions */}
        {!editMode && (
          <div className="mt-5 space-y-2.5">
            <button
              onClick={generateReply}
              className="btn-primary flex items-center justify-center gap-2"
              data-testid="generate-ai-reply-button"
            >
              <Sparkles size={18} />
              AI ile Cevap Öner
            </button>

            {!review.has_reply && (
              <button
                onClick={() => { setEditMode(true); setReplyText(''); }}
                className="btn-secondary flex items-center justify-center gap-2"
                data-testid="manual-reply-button"
              >
                <Pencil size={16} />
                Manuel Yanıt Yaz
              </button>
            )}

            {review.has_reply && (
              <button
                onClick={deleteReply}
                disabled={deleting}
                className="btn-danger flex items-center justify-center gap-2"
                data-testid="delete-reply-button"
              >
                {deleting ? <span className="spinner spinner-dark" /> : <><Trash2 size={16} /> Yanıtı Sil</>}
              </button>
            )}
          </div>
        )}
      </div>

      {/* AI Suggestions Bottom Sheet */}
      {showSheet && (
        <>
          <div className="sheet-overlay animate-fade-in" onClick={() => setShowSheet(false)} data-testid="sheet-overlay" />
          <div className="sheet-content animate-slide-up" data-testid="ai-suggestions-sheet">
            <div className="sheet-handle" />
            <div className="p-5">
              <div className="flex items-center justify-between mb-4">
                <h3 className="font-heading text-lg font-semibold text-[#0A0A0A]">AI Cevap Önerileri</h3>
                <button onClick={() => setShowSheet(false)} className="p-1.5 rounded-lg hover:bg-[#F5F5F5]" data-testid="close-sheet-button">
                  <X size={20} strokeWidth={1.5} />
                </button>
              </div>

              {generating ? (
                <div className="flex flex-col items-center py-8" data-testid="generating-spinner">
                  <div className="w-10 h-10 spinner spinner-dark mb-3" />
                  <p className="text-sm text-[#525252]">AI cevap üretiyor...</p>
                </div>
              ) : suggestions.length > 0 ? (
                <div className="space-y-3">
                  {suggestions[0]?.reasoning_short && (
                    <p className="text-xs text-[#525252] bg-[#FAFAFA] p-3 rounded-lg border border-[#E5E5E5]" data-testid="ai-reasoning">
                      {suggestions[0].reasoning_short}
                    </p>
                  )}

                  {suggestions.map((s) => (
                    <div
                      key={s._id || s.style}
                      className={`suggestion-card ${selectedSuggestion === (s._id || s.style) ? 'selected' : ''}`}
                      onClick={() => selectSuggestion(s)}
                      data-testid={`suggestion-${s.style}`}
                    >
                      <div className="flex items-center justify-between mb-2">
                        <span className="text-xs uppercase tracking-[0.15em] font-semibold text-[#003BFF]">
                          {styleLabels[s.style] || s.style}
                        </span>
                        {selectedSuggestion === (s._id || s.style) && (
                          <Check size={16} className="text-[#003BFF]" />
                        )}
                      </div>
                      <p className="text-sm text-[#0A0A0A] leading-relaxed">
                        {s.generated_text || s.text}
                      </p>
                    </div>
                  ))}

                  {/* Edit + Publish */}
                  {selectedSuggestion && (
                    <div className="mt-4 pt-4 border-t border-[#E5E5E5]">
                      <p className="text-xs uppercase tracking-[0.15em] font-medium text-[#525252] mb-2">Düzenle ve Gönder</p>
                      <textarea
                        data-testid="sheet-reply-textarea"
                        className="reply-textarea"
                        value={replyText}
                        onChange={(e) => setReplyText(e.target.value)}
                      />
                      <button
                        onClick={publishReply}
                        disabled={publishing || !replyText.trim()}
                        className="btn-primary flex items-center justify-center gap-2 mt-3"
                        data-testid="sheet-publish-button"
                      >
                        {publishing ? <span className="spinner" /> : <><Send size={16} /> Google'a Gönder</>}
                      </button>
                    </div>
                  )}
                </div>
              ) : (
                <p className="text-center text-sm text-[#A0A0A0] py-6" data-testid="no-suggestions">
                  Henüz öneri oluşturulmadı
                </p>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
}
