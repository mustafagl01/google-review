import React, { useState, useEffect } from 'react';
import api from '../api';
import BottomNav from './BottomNav';
import { MapPin, CheckCircle2, Circle, ExternalLink } from 'lucide-react';

export default function Locations() {
  const [locations, setLocations] = useState([]);
  const [loading, setLoading] = useState(true);
  const [googleConnected, setGoogleConnected] = useState(false);

  useEffect(() => {
    (async () => {
      try {
        const [locRes, accRes] = await Promise.all([
          api.get('/google/locations'),
          api.get('/google/accounts'),
        ]);
        setLocations(locRes.data.locations || []);
        setGoogleConnected((accRes.data.accounts || []).length > 0);
      } catch {}
      setLoading(false);
    })();
  }, []);

  const connectGoogle = async () => {
    try {
      const { data } = await api.get('/google/oauth/start');
      if (data.auth_url) window.location.href = data.auth_url;
    } catch (err) {
      console.error(err);
    }
  };

  const toggleLocation = async (locId, currentStatus) => {
    try {
      if (!currentStatus) {
        await api.post('/locations/connect', { location_ids: [locId] });
      }
      setLocations((prev) =>
        prev.map((l) => (l._id === locId ? { ...l, is_connected: !l.is_connected } : l))
      );
    } catch {}
  };

  if (loading) {
    return (
      <div className="flex justify-center items-center min-h-screen" data-testid="locations-loading">
        <div className="w-8 h-8 spinner spinner-dark" />
      </div>
    );
  }

  return (
    <div className="pb-20" data-testid="locations-page">
      {/* Header */}
      <div className="sticky-header">
        <div className="px-5 py-4">
          <h1 className="font-heading text-xl font-bold tracking-tight text-[#0A0A0A]">Konumlar</h1>
          <p className="text-xs text-[#525252] mt-0.5">Google Business Profile konumlarınız</p>
        </div>
      </div>

      <div className="px-5 pt-5">
        {/* Google Connect */}
        <div className="mb-5">
          <button
            onClick={connectGoogle}
            className="btn-secondary flex items-center justify-center gap-2"
            data-testid="connect-google-button"
          >
            <svg width="18" height="18" viewBox="0 0 24 24"><path fill="#4285F4" d="M22.56 12.25c0-.78-.07-1.53-.2-2.25H12v4.26h5.92a5.06 5.06 0 0 1-2.2 3.32v2.77h3.57c2.08-1.92 3.28-4.74 3.28-8.1z"/><path fill="#34A853" d="M12 23c2.97 0 5.46-.98 7.28-2.66l-3.57-2.77c-.98.66-2.23 1.06-3.71 1.06-2.86 0-5.29-1.93-6.16-4.53H2.18v2.84C3.99 20.53 7.7 23 12 23z"/><path fill="#FBBC05" d="M5.84 14.09c-.22-.66-.35-1.36-.35-2.09s.13-1.43.35-2.09V7.07H2.18C1.43 8.55 1 10.22 1 12s.43 3.45 1.18 4.93l2.85-2.22.81-.62z"/><path fill="#EA4335" d="M12 5.38c1.62 0 3.06.56 4.21 1.64l3.15-3.15C17.45 2.09 14.97 1 12 1 7.7 1 3.99 3.47 2.18 7.07l3.66 2.84c.87-2.6 3.3-4.53 6.16-4.53z"/></svg>
            Google Business Profile Bağla
          </button>
          {googleConnected && (
            <p className="text-xs text-[#34C759] mt-2 flex items-center gap-1">
              <CheckCircle2 size={13} /> Google hesabı bağlı
            </p>
          )}
        </div>

        {/* Locations List */}
        {locations.length === 0 ? (
          <div className="text-center py-12" data-testid="no-locations">
            <div className="w-14 h-14 bg-[#F0F4FF] rounded-2xl flex items-center justify-center mx-auto mb-3">
              <MapPin size={24} className="text-[#003BFF]" strokeWidth={1.5} />
            </div>
            <p className="text-[#0A0A0A] font-medium mb-1">Konum bulunamadı</p>
            <p className="text-sm text-[#A0A0A0]">Google hesabınızı bağlayarak konumlarınızı ekleyin</p>
          </div>
        ) : (
          <div className="space-y-2" data-testid="locations-list">
            {locations.map((loc) => (
              <div
                key={loc._id}
                className="flex items-center gap-3 p-4 border border-[#E5E5E5] rounded-lg"
                data-testid={`location-item-${loc._id}`}
              >
                <button
                  onClick={() => toggleLocation(loc._id, loc.is_connected)}
                  className="flex-shrink-0"
                  data-testid={`toggle-location-${loc._id}`}
                >
                  {loc.is_connected ? (
                    <CheckCircle2 size={22} className="text-[#003BFF]" />
                  ) : (
                    <Circle size={22} className="text-[#E5E5E5]" />
                  )}
                </button>
                <div className="flex-1 min-w-0">
                  <p className="text-sm font-medium text-[#0A0A0A] truncate">{loc.title}</p>
                  <p className="text-xs text-[#525252] truncate">{loc.address}</p>
                  {loc.phone && <p className="text-xs text-[#A0A0A0]">{loc.phone}</p>}
                </div>
                <MapPin size={16} className="text-[#A0A0A0] flex-shrink-0" strokeWidth={1.5} />
              </div>
            ))}
          </div>
        )}
      </div>

      <BottomNav />
    </div>
  );
}
