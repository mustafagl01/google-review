import React from 'react';
import { useNavigate, useLocation } from 'react-router-dom';
import { Inbox, MapPin, Settings, LogOut } from 'lucide-react';
import { useAuth } from '../contexts/AuthContext';

export default function BottomNav() {
  const navigate = useNavigate();
  const location = useLocation();
  const { logout } = useAuth();
  const path = location.pathname;

  const items = [
    { icon: Inbox, label: 'Yorumlar', to: '/', active: path === '/' },
    { icon: MapPin, label: 'Konumlar', to: '/locations', active: path === '/locations' },
    { icon: Settings, label: 'Ayarlar', to: '/settings', active: path === '/settings' },
  ];

  return (
    <nav className="bottom-nav" data-testid="bottom-navigation">
      <div className="flex items-center justify-around py-2">
        {items.map((item) => (
          <button
            key={item.to}
            onClick={() => navigate(item.to)}
            className={`flex flex-col items-center gap-0.5 px-4 py-1.5 rounded-lg transition-colors ${
              item.active ? 'text-[#003BFF]' : 'text-[#A0A0A0]'
            }`}
            data-testid={`nav-${item.label.toLowerCase()}`}
          >
            <item.icon size={20} strokeWidth={item.active ? 2 : 1.5} />
            <span className="text-[10px] font-medium">{item.label}</span>
          </button>
        ))}
        <button
          onClick={logout}
          className="flex flex-col items-center gap-0.5 px-4 py-1.5 rounded-lg text-[#A0A0A0] transition-colors"
          data-testid="nav-logout"
        >
          <LogOut size={20} strokeWidth={1.5} />
          <span className="text-[10px] font-medium">Çıkış</span>
        </button>
      </div>
    </nav>
  );
}
