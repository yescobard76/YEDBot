export type Auth =
  | { kind: 'basic'; user: string; password: string }
  | { kind: 'token'; token: string };

const KEY = 'yed_auth';

export function basicEncode(value: string): string {
  const bytes = new TextEncoder().encode(value);
  let binary = '';
  bytes.forEach((b) => {
    binary += String.fromCharCode(b);
  });
  return btoa(binary);
}

export function getAuth(): Auth | null {
  try {
    const raw = localStorage.getItem(KEY);
    if (!raw) return null;
    const parsed = JSON.parse(raw);
    if (parsed?.kind === 'token' && typeof parsed.token === 'string' && parsed.token) {
      return { kind: 'token', token: parsed.token };
    }
    if (parsed?.kind === 'basic' && typeof parsed.user === 'string' && typeof parsed.password === 'string') {
      return { kind: 'basic', user: parsed.user, password: parsed.password };
    }
  } catch {
    /* ignore bad storage */
  }
  return null;
}

export function setAuth(auth: Auth | null): void {
  try {
    if (auth) localStorage.setItem(KEY, JSON.stringify(auth));
    else localStorage.removeItem(KEY);
  } catch {
    /* ignore storage errors */
  }
}

export function authHeader(auth: Auth): string {
  if (auth.kind === 'token') return `Bearer ${auth.token}`;
  return `Basic ${basicEncode(`${auth.user}:${auth.password}`)}`;
}
