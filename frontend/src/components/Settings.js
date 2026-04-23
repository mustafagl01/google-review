import React, { useState, useEffect } from 'react';
import api from '../api';
import BottomNav from './BottomNav';
import { Save, Volume2 } from 'lucide-react';

export default function Settings() {
  const [settings, setSettings] = useState({
    business_name: '',
    tone_of_voice: 'Samimi ve profesyonel',
    signature_text: '',
    default_language: 'tr',
  });
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    (async () => {
      try {
        const { data } = await api.get('/settings/brand');
        setSettings({
          business_name: data.business_name || '',
          tone_of_voice: data.tone_of_voice || 'Samimi ve profesyonel',
          signature_text: data.signature_text || '',
          default_language: data.default_language || 'tr',
        });
      } catch {}
      setLoading(false);
    })();
  }, []);

  const handleSave = async () => {
    setSaving(true);
    try {
      await api.put('/settings/brand', settings);
      setSaved(true);
      setTimeout(() => setSaved(false), 3000);
    } catch {}
    setSaving(false);
  };

  const tones = [
    'Samimi ve profesyonel',
    'Resmi ve kurumsal',
    'Samimi ve arkadaşça',
    'Minimal ve kısa',
    'Empati odaklı',
  ];

  if (loading) {
    return (
      <div className="flex justify-center items-center min-h-screen" data-testid="settings-loading">
        <div className="w-8 h-8 spinner spinner-dark" />
      </div>
    );
  }

  return (
    <div className="pb-20" data-testid="settings-page">
      {/* Toast */}
      {saved && (
        <div className="fixed top-4 left-1/2 -translate-x-1/2 z-50 bg-[#0A0A0A] text-white px-4 py-2.5 rounded-lg text-sm font-medium animate-fade-in" data-testid="saved-toast">
          Ayarlar kaydedildi
        </div>
      )}

      {/* Header */}
      <div className="sticky-header">
        <div className="px-5 py-4">
          <h1 className="font-heading text-xl font-bold tracking-tight text-[#0A0A0A]">Marka Ayarları</h1>
          <p className="text-xs text-[#525252] mt-0.5">AI cevaplarının tonunu işletmene göre ayarla</p>
        </div>
      </div>

      <div className="px-5 pt-5 space-y-5">
        {/* Business Name */}
        <div>
          <label className="block text-xs uppercase tracking-[0.2em] font-medium text-[#525252] mb-2">
            İşletme Adı
          </label>
          <input
            data-testid="brand-business-name"
            className="input-field"
            value={settings.business_name}
            onChange={(e) => setSettings({ ...settings, business_name: e.target.value })}
            placeholder="Istanbul Cafe & Bistro"
          />
        </div>

        {/* Tone */}
        <div>
          <label className="block text-xs uppercase tracking-[0.2em] font-medium text-[#525252] mb-2">
            <Volume2 size={13} className="inline mr-1 mb-0.5" strokeWidth={1.5} />
            Yanıt Tonu
          </label>
          <div className="space-y-2" data-testid="tone-options">
            {tones.map((tone) => (
              <button
                key={tone}
                onClick={() => setSettings({ ...settings, tone_of_voice: tone })}
                className={`w-full text-left px-4 py-3 rounded-lg border text-sm transition-all ${
                  settings.tone_of_voice === tone
                    ? 'border-[#003BFF] bg-[#F0F4FF] text-[#003BFF] font-medium'
                    : 'border-[#E5E5E5] bg-white text-[#525252]'
                }`}
                data-testid={`tone-${tone.replace(/\s+/g, '-').toLowerCase()}`}
              >
                {tone}
              </button>
            ))}
          </div>
        </div>

        {/* Signature */}
        <div>
          <label className="block text-xs uppercase tracking-[0.2em] font-medium text-[#525252] mb-2">
            İmza Metni
          </label>
          <input
            data-testid="brand-signature"
            className="input-field"
            value={settings.signature_text}
            onChange={(e) => setSettings({ ...settings, signature_text: e.target.value })}
            placeholder="Istanbul Cafe & Bistro Ekibi"
          />
          <p className="text-[11px] text-[#A0A0A0] mt-1">AI cevaplarının sonuna eklenecek</p>
        </div>

        {/* Language */}
        <div>
          <label className="block text-xs uppercase tracking-[0.2em] font-medium text-[#525252] mb-2">
            Varsayılan Dil
          </label>
          <select
            data-testid="brand-language"
            className="input-field"
            value={settings.default_language}
            onChange={(e) => setSettings({ ...settings, default_language: e.target.value })}
          >
            <option value="tr">Türkçe</option>
            <option value="en">English</option>
          </select>
        </div>

        {/* Save Button */}
        <button
          onClick={handleSave}
          disabled={saving}
          className="btn-primary flex items-center justify-center gap-2"
          data-testid="save-brand-settings"
        >
          {saving ? <span className="spinner" /> : <><Save size={16} /> Kaydet</>}
        </button>
      </div>

      <BottomNav />
    </div>
  );
}
