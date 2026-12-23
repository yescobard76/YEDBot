import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { AppProvider } from './store';
import { AlertsProvider } from './alerts';
import { UIModeProvider } from './mode';
import { ThemeProvider } from './theme';
import './styles.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <ThemeProvider>
      <UIModeProvider>
        <AppProvider>
          <AlertsProvider>
            <App />
          </AlertsProvider>
        </AppProvider>
      </UIModeProvider>
    </ThemeProvider>
  </React.StrictMode>,
);
