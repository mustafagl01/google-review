import React, { useState } from 'react';
import { Link } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import { formatApiError } from '../api';
import { Mail, Lock, User, Eye, EyeOff } from 'lucide-react';

export default function Register() {
  const { register } = useAuth();
  const [fullName, setFullName] = useState('');
  const [email, setEmail] = useState('');
  const [password, setPassword] = useState('');
  const [showPw, setShowPw] = useState(false);
  const [error, setError] = useState('');
  const [loading, setLoading] = useState(false);

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    if (password.length < 6) { setError('Şifre en az 6 karakter olmalıdır'); return; }
    setLoading(true);
    try {
      await register(email, password, fullName);
    } catch (err) {
      setError(formatApiError(err.response?.data?.detail));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen flex flex-col" data-testid="register-page">
      <div className="relative h-48 overflow-hidden">
        <img
          src="https://images.pexels.com/photos/12811610/pexels-photo-12811610.jpeg?auto=compress&cs=tinysrgb&dpr=2&h=650&w=940"
          alt=""
          className="w-full h-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-b from-black/20 to-white" />
        <div className="absolute bottom-4 left-5">
          <h1 className="font-heading text-2xl font-bold tracking-tight text-[#0A0A0A]">
            YorumKutusu
          </h1>
          <p className="text-sm text-[#525252] mt-0.5">Yorumlarını tek yerden yönet</p>
        </div>
      </div>

      <div className="flex-1 px-5 pt-8 pb-8">
        <h2 className="font-heading text-xl font-semibold text-[#0A0A0A] mb-1">Kayıt Ol</h2>
        <p className="text-sm text-[#525252] mb-6">Yeni hesap oluşturun</p>

        {error && (
          <div className="mb-4 p-3 bg-[#FFF1F0] border border-[#FFCCCB] rounded-lg text-sm text-[#FF3B30]" data-testid="register-error">
            {error}
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs uppercase tracking-[0.2em] font-medium text-[#525252] mb-2">Ad Soyad</label>
            <div className="relative">
              <User className="absolute left-3 top-1/2 -translate-y-1/2 text-[#A0A0A0]" size={18} strokeWidth={1.5} />
              <input
                data-testid="register-name-input"
                type="text"
                className="input-field pl-10"
                placeholder="Ad Soyad"
                value={fullName}
                onChange={(e) => setFullName(e.target.value)}
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs uppercase tracking-[0.2em] font-medium text-[#525252] mb-2">E-posta</label>
            <div className="relative">
              <Mail className="absolute left-3 top-1/2 -translate-y-1/2 text-[#A0A0A0]" size={18} strokeWidth={1.5} />
              <input
                data-testid="register-email-input"
                type="email"
                className="input-field pl-10"
                placeholder="ornek@email.com"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                required
              />
            </div>
          </div>

          <div>
            <label className="block text-xs uppercase tracking-[0.2em] font-medium text-[#525252] mb-2">Şifre</label>
            <div className="relative">
              <Lock className="absolute left-3 top-1/2 -translate-y-1/2 text-[#A0A0A0]" size={18} strokeWidth={1.5} />
              <input
                data-testid="register-password-input"
                type={showPw ? 'text' : 'password'}
                className="input-field pl-10 pr-10"
                placeholder="En az 6 karakter"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                required
              />
              <button
                type="button"
                onClick={() => setShowPw(!showPw)}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-[#A0A0A0]"
              >
                {showPw ? <EyeOff size={18} strokeWidth={1.5} /> : <Eye size={18} strokeWidth={1.5} />}
              </button>
            </div>
          </div>

          <button
            type="submit"
            className="btn-primary flex items-center justify-center gap-2"
            disabled={loading}
            data-testid="register-submit-button"
          >
            {loading ? <span className="spinner" /> : 'Kayıt Ol'}
          </button>
        </form>

        <p className="text-center text-sm text-[#525252] mt-6">
          Zaten hesabınız var mı?{' '}
          <Link to="/login" className="text-[#003BFF] font-medium" data-testid="goto-login-link">
            Giriş Yap
          </Link>
        </p>
      </div>
    </div>
  );
}
