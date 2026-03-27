import React, { useState } from 'react';
import { Link, useNavigate, useLocation } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';

export default function Navbar() {
  const { user, logoutUser } = useAuth();
  const navigate = useNavigate();
  const loc = useLocation();
  const [menuOpen, setMenuOpen] = useState(false);

  const handleLogout = () => {
    logoutUser();
    navigate('/login');
  };

  const active = (path) => loc.pathname === path || loc.pathname.startsWith(path + '/');

  return (
    <>
      <nav style={{
        background: 'var(--green-dark)', color: '#fff', height: 'var(--nav-h)',
        display: 'flex', alignItems: 'center', justifyContent: 'space-between',
        padding: '0 24px', position: 'sticky', top: 0, zIndex: 500,
        boxShadow: '0 2px 16px rgba(0,0,0,0.25)',
      }}>
        {/* Logo */}
        <Link to="/" style={{ display: 'flex', alignItems: 'center', gap: 10, textDecoration: 'none', color: '#fff' }}>
          <div style={{ width: 36, height: 36, background: 'var(--gold)', borderRadius: 9, display: 'flex', alignItems: 'center', justifyContent: 'center', fontSize: 18, fontWeight: 700, flexShrink: 0 }}>⚖️</div>
          <span style={{ fontFamily: "'Baloo Da 2', cursive", fontSize: 20, fontWeight: 700, letterSpacing: '-.3px' }}>
            RiskShare <span style={{ color: 'var(--gold)', fontWeight: 800 }}>BD</span>
          </span>
        </Link>

        {/* Desktop Links */}
        <div className="hide-mobile" style={{ display: 'flex', alignItems: 'center', gap: 4 }}>
          <NavLink to="/market" label="মার্কেট" active={active('/market')} />
          {user && <NavLink to="/dashboard" label="ড্যাশবোর্ড" active={active('/dashboard')} />}
          {user?.is_admin && <NavLink to="/admin" label="অ্যাডমিন" active={active('/admin')} />}
        </div>

        {/* Auth */}
        <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
          {user ? (
            <>
              <span style={{ fontSize: 13, opacity: .8, marginRight: 4 }} className="hide-mobile">
                👤 {user.user_id ? `#${user.user_id}` : ''}
              </span>
              <button onClick={handleLogout} style={{ background: 'rgba(255,255,255,0.12)', border: '1px solid rgba(255,255,255,0.2)', color: '#fff', padding: '6px 14px', borderRadius: 7, cursor: 'pointer', fontSize: 13, fontFamily: 'inherit', fontWeight: 600, transition: 'all .2s' }}
                onMouseOver={e => e.target.style.background = 'rgba(255,255,255,0.22)'}
                onMouseOut={e => e.target.style.background = 'rgba(255,255,255,0.12)'}>
                লগআউট
              </button>
            </>
          ) : (
            <>
              <Link to="/login" style={{ color: 'rgba(255,255,255,0.85)', textDecoration: 'none', fontSize: 14, fontWeight: 500, padding: '6px 12px', borderRadius: 6 }}>লগইন</Link>
              <Link to="/register" style={{ background: 'var(--gold)', color: 'var(--green-dark)', padding: '7px 16px', borderRadius: 7, textDecoration: 'none', fontSize: 14, fontWeight: 700 }}>নিবন্ধন</Link>
            </>
          )}
        </div>
      </nav>
    </>
  );
}

function NavLink({ to, label, active }) {
  return (
    <Link to={to} style={{
      color: active ? '#fff' : 'rgba(255,255,255,0.75)',
      textDecoration: 'none', padding: '7px 14px', borderRadius: 7,
      fontSize: 14, fontWeight: active ? 600 : 500,
      background: active ? 'rgba(255,255,255,0.15)' : 'transparent',
      transition: 'all .2s',
    }}
      onMouseOver={e => { if (!active) e.currentTarget.style.background = 'rgba(255,255,255,0.1)'; }}
      onMouseOut={e => { if (!active) e.currentTarget.style.background = 'transparent'; }}>
      {label}
    </Link>
  );
}
