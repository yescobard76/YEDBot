import React, { useState } from 'react';
import { Auth } from '../auth';
import type { LoginResult } from '../store';

export default function LoginScreen({ onLogin }: { onLogin: (auth: Auth) => Promise<LoginResult> }) {
  const [mode, setMode] = useState<'basic' | 'token'>('basic');
  const [user, setUser] = useState('');
  const [password, setPassword] = useState('');
  const [token, setToken] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (mode === 'token' && !token.trim()) {
      setError('Escribe el token.');
      return;
    }
    if (mode === 'basic' && !user.trim()) {
      setError('Escribe el usuario.');
      return;
    }
    const auth: Auth = mode === 'token' ? { kind: 'token', token: token.trim() } : { kind: 'basic', user: user.trim(), password };
    setBusy(true);
    setError('');
    const result = await onLogin(auth);
    setBusy(false);
    if (result === 'auth') setError('No se pudo entrar. Revisa los datos.');
    else if (result === 'network') setError('No se pudo conectar con el servidor. Revisa que el motor esté encendido.');
  };

  return (
    <div className="login-screen">
      <form className="login-card" onSubmit={submit}>
        <div className="login-brand">YEDTradingBot</div>
        <p className="login-sub">Inicia sesión para ver el dashboard.</p>
        <div className="segmented">
          <button
            type="button"
            className={`seg-btn ${mode === 'basic' ? 'active' : ''}`}
            onClick={() => {
              setMode('basic');
              setError('');
            }}
          >
            Usuario y contraseña
          </button>
          <button
            type="button"
            className={`seg-btn ${mode === 'token' ? 'active' : ''}`}
            onClick={() => {
              setMode('token');
              setError('');
            }}
          >
            Token
          </button>
        </div>
        {mode === 'basic' ? (
          <>
            <div className="field">
              <label htmlFor="login-user">Usuario</label>
              <input
                id="login-user"
                className="input"
                value={user}
                onChange={(e) => setUser(e.target.value)}
                autoComplete="username"
                autoFocus
              />
            </div>
            <div className="field">
              <label htmlFor="login-password">Contraseña</label>
              <input
                id="login-password"
                className="input"
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                autoComplete="current-password"
              />
            </div>
          </>
        ) : (
          <div className="field">
            <label htmlFor="login-token">Token</label>
            <input
              id="login-token"
              className="input"
              type="password"
              value={token}
              onChange={(e) => setToken(e.target.value)}
              autoComplete="off"
              autoFocus
            />
          </div>
        )}
        {error && <div className="login-error">{error}</div>}
        <button className="btn primary block" type="submit" disabled={busy}>
          {busy ? 'Entrando…' : 'Entrar'}
        </button>
      </form>
    </div>
  );
}
