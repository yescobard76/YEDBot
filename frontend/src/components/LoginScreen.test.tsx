import React from 'react';
import { fireEvent, render, screen, waitFor } from '@testing-library/react';
import { describe, expect, it, vi } from 'vitest';
import { I18nProvider } from '../i18n';
import LoginScreen from './LoginScreen';

describe('LoginScreen', () => {
  it('submits user and password', async () => {
    const onLogin = vi.fn().mockResolvedValue('ok');
    render(<LoginScreen onLogin={onLogin} />);

    fireEvent.change(screen.getByLabelText('Usuario'), { target: { value: 'yoanis' } });
    fireEvent.change(screen.getByLabelText('Contraseña'), { target: { value: 'pw' } });
    fireEvent.click(screen.getByRole('button', { name: 'Entrar' }));

    await waitFor(() => expect(onLogin).toHaveBeenCalledWith({ kind: 'basic', user: 'yoanis', password: 'pw' }));
  });

  it('submits a token', async () => {
    const onLogin = vi.fn().mockResolvedValue('ok');
    render(<LoginScreen onLogin={onLogin} />);

    fireEvent.click(screen.getByRole('button', { name: 'Token' }));
    fireEvent.change(screen.getByLabelText('Token'), { target: { value: ' secret ' } });
    fireEvent.click(screen.getByRole('button', { name: 'Entrar' }));

    await waitFor(() => expect(onLogin).toHaveBeenCalledWith({ kind: 'token', token: 'secret' }));
  });

  it('shows an error when login fails', async () => {
    const onLogin = vi.fn().mockResolvedValue('auth');
    render(<LoginScreen onLogin={onLogin} />);

    fireEvent.change(screen.getByLabelText('Usuario'), { target: { value: 'yoanis' } });
    fireEvent.change(screen.getByLabelText('Contraseña'), { target: { value: 'bad' } });
    fireEvent.click(screen.getByRole('button', { name: 'Entrar' }));

    expect(await screen.findByText('No se pudo entrar. Revisa los datos.')).toBeInTheDocument();
  });

  it('shows a connection error when the server is down', async () => {
    const onLogin = vi.fn().mockResolvedValue('network');
    render(<LoginScreen onLogin={onLogin} />);

    fireEvent.change(screen.getByLabelText('Usuario'), { target: { value: 'yoanis' } });
    fireEvent.change(screen.getByLabelText('Contraseña'), { target: { value: 'pw' } });
    fireEvent.click(screen.getByRole('button', { name: 'Entrar' }));

    expect(
      await screen.findByText('No se pudo conectar con el servidor. Revisa que el motor esté encendido.'),
    ).toBeInTheDocument();
    expect(screen.queryByText('No se pudo entrar. Revisa los datos.')).not.toBeInTheDocument();
  });

  it('asks for the user before sending', () => {
    const onLogin = vi.fn();
    render(<LoginScreen onLogin={onLogin} />);

    fireEvent.click(screen.getByRole('button', { name: 'Entrar' }));

    expect(screen.getByText('Escribe el usuario.')).toBeInTheDocument();
    expect(onLogin).not.toHaveBeenCalled();
  });

  it('translates a visible error when the language changes', async () => {
    window.localStorage.clear();
    const onLogin = vi.fn().mockResolvedValue('auth');
    render(
      <I18nProvider>
        <LoginScreen onLogin={onLogin} />
      </I18nProvider>,
    );

    fireEvent.change(screen.getByLabelText('Usuario'), { target: { value: 'yoanis' } });
    fireEvent.click(screen.getByRole('button', { name: 'Entrar' }));
    expect(await screen.findByText('No se pudo entrar. Revisa los datos.')).toBeInTheDocument();

    fireEvent.click(screen.getByRole('button', { name: 'EN' }));
    expect(screen.getByText('Could not log in. Check your details.')).toBeInTheDocument();
    window.localStorage.clear();
  });
});
