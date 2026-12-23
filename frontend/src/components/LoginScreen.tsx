import React, { useState } from 'react';
import { Auth } from '../auth';
import type { LoginResult } from '../store';
import { LanguageSwitch, useI18n } from '../i18n';

export default function LoginScreen({ onLogin }: { onLogin: (auth: Auth) => Promise<LoginResult> }) {
  const { t } = useI18n();
  const [mode, setMode] = useState<'basic' | 'token'>('basic');
  const [user, setUser] = useState('');
  const [password, setPassword] = useState('');
  const [token, setToken] = useState('');
  const [error, setError] = useState('');
  const [busy, setBusy] = useState(false);

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (mode === 'token' && !token.trim()) {
      setError(t('Escribe el token.'));
      return;
    }
    if (mode === 'basic' && !user.trim()) {
      setError(t('Escribe el usuario.'));
      return;
    }
    const auth: Auth = mode === 'token' ? { kind: 'token', token: token.trim() } : { kind: 'basic', user: user.trim(), password };
    setBusy(true);
    setError('');
    const result = await onLogin(auth);
    setBusy(false);
    if (result === 'auth') setError(t('No se pudo entrar. Revisa los datos.'));
    else if (result === 'network') setError(t('No se pudo conectar con el servidor. Revisa que el motor esté encendido.'));
  };

  return (
    <main className="login-screen">
      <form className="login-card" onSubmit={submit}>
        <div className="login-lang">
          <LanguageSwitch />
        </div>
        <h1 className="login-brand">YEDTradingBot</h1>
        <p className="login-sub">{t('Entra para ver el panel.')}</p>
        <div className="segmented" role="group" aria-label={t('Método de inicio de sesión')}>
          <button
            type="button"
            className={`seg-btn ${mode === 'basic' ? 'active' : ''}`}
            aria-pressed={mode === 'basic'}
            onClick={() => {
              setMode('basic');
              setError('');
            }}
          >
            {t('Usuario y contraseña')}
          </button>
          <button
            type="button"
            className={`seg-btn ${mode === 'token' ? 'active' : ''}`}
            aria-pressed={mode === 'token'}
            onClick={() => {
              setMode('token');
              setError('');
            }}
          >
            {t('Token')}
          </button>
        </div>
        {mode === 'basic' ? (
          <>
            <div className="field">
              <label htmlFor="login-user">{t('Usuario')}</label>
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
              <label htmlFor="login-password">{t('Contraseña')}</label>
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
            <label htmlFor="login-token">{t('Token')}</label>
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
        {error && <div className="login-error" role="alert">{error}</div>}
        <button className="btn primary block" type="submit" disabled={busy}>
          {busy ? t('Entrando…') : t('Entrar')}
        </button>
      </form>
    </main>
  );
}
