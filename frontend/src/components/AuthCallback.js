import { useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';
import api from '../api';

export default function AuthCallback() {
  const navigate = useNavigate();
  const { setUserData } = useAuth();
  const hasProcessed = useRef(false);

  useEffect(() => {
    if (hasProcessed.current) return;
    hasProcessed.current = true;

    const processSession = async () => {
      try {
        const hash = window.location.hash;
        console.log('[AuthCallback] Hash:', hash);
        const sessionId = new URLSearchParams(hash.substring(1)).get('session_id');
        console.log('[AuthCallback] Session ID:', sessionId ? sessionId.substring(0, 20) + '...' : 'null');
        if (!sessionId) {
          console.log('[AuthCallback] No session_id found, redirecting to login');
          navigate('/login', { replace: true });
          return;
        }
        console.log('[AuthCallback] Exchanging session_id...');
        const { data } = await api.post('/auth/google/session', { session_id: sessionId });
        console.log('[AuthCallback] Session exchange success:', data?.email);
        setUserData(data);
        // Clear hash and navigate to home
        window.history.replaceState(null, '', '/');
        navigate('/', { replace: true, state: { user: data } });
      } catch (err) {
        console.error('[AuthCallback] Error:', err?.response?.status, err?.response?.data);
        navigate('/login', { replace: true });
      }
    };

    processSession();
  }, [navigate, setUserData]);

  return (
    <div className="flex items-center justify-center min-h-screen" data-testid="auth-callback">
      <div className="text-center">
        <div className="w-10 h-10 border-3 border-[#003BFF] border-t-transparent rounded-full animate-spin mx-auto mb-4" />
        <p className="text-[#525252] font-body text-sm">Google ile giriş yapılıyor...</p>
      </div>
    </div>
  );
}
