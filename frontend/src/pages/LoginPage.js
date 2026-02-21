import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../contexts/AuthContext';

export default function LoginPage() {
  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError]     = useState('');
  const [loading, setLoading] = useState(false);
  const { login } = useAuth();
  const navigate = useNavigate();

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError('');
    setLoading(true);
    try {
      await login(username, password);
      navigate('/');
    } catch (err) {
      setError(
        err.response?.data?.detail ||
        'Invalid username or password. Please try again.'
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <div style={s.page}>
      <div style={s.card}>
        <div style={s.header}>
          <div style={s.logo}>📄</div>
          <h1 style={s.title}>PDF Card Extractor</h1>
          <p style={s.subtitle}>Nepal Voter Registry Digitisation System</p>
        </div>

        {error && <div style={s.error}>{error}</div>}

        <form onSubmit={handleSubmit}>
          <div style={s.field}>
            <label style={s.label}>Username</label>
            <input
              style={s.input}
              type="text"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              placeholder="Enter username"
              required
              autoFocus
            />
          </div>
          <div style={s.field}>
            <label style={s.label}>Password</label>
            <input
              style={s.input}
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter password"
              required
            />
          </div>
          <button style={loading ? s.btnDisabled : s.btn} type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  );
}

const s = {
  page: {
    minHeight: '100vh', display: 'flex', alignItems: 'center', justifyContent: 'center',
    background: 'linear-gradient(135deg, #1e3a8a 0%, #1d4ed8 100%)',
  },
  card: {
    background: '#fff', borderRadius: 12, padding: '40px 48px',
    width: '100%', maxWidth: 420,
    boxShadow: '0 20px 60px rgba(0,0,0,0.3)',
  },
  header: { textAlign: 'center', marginBottom: 32 },
  logo: { fontSize: 48, marginBottom: 12 },
  title: { fontSize: 24, fontWeight: 700, color: '#111827', marginBottom: 4 },
  subtitle: { fontSize: 13, color: '#6b7280' },
  error: {
    background: '#fef2f2', border: '1px solid #fecaca', color: '#dc2626',
    padding: '10px 14px', borderRadius: 6, marginBottom: 20, fontSize: 14,
  },
  field: { marginBottom: 20 },
  label: { display: 'block', marginBottom: 6, fontSize: 14, fontWeight: 500, color: '#374151' },
  input: {
    width: '100%', padding: '10px 14px', border: '1.5px solid #d1d5db',
    borderRadius: 6, fontSize: 15, outline: 'none', transition: 'border-color 0.2s',
  },
  btn: {
    width: '100%', padding: '12px', background: '#1d4ed8', color: '#fff',
    border: 'none', borderRadius: 6, fontSize: 15, fontWeight: 600,
    cursor: 'pointer', marginTop: 8,
  },
  btnDisabled: {
    width: '100%', padding: '12px', background: '#93c5fd', color: '#fff',
    border: 'none', borderRadius: 6, fontSize: 15, fontWeight: 600,
    cursor: 'not-allowed', marginTop: 8,
  },
};
