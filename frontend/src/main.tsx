import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import { AppProvider } from './store';
import { AlertsProvider } from './alerts';
import { PriceAlertsProvider } from './priceAlerts';
import { UIModeProvider } from './mode';
import { ThemeProvider } from './theme';
import { I18nProvider } from './i18n';
import './themes.css';
import './styles.css';

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <I18nProvider>
      <ThemeProvider>
        <UIModeProvider>
          <AppProvider>
            <AlertsProvider>
              <PriceAlertsProvider>
                <App />
              </PriceAlertsProvider>
            </AlertsProvider>
          </AppProvider>
        </UIModeProvider>
      </ThemeProvider>
    </I18nProvider>
  </React.StrictMode>,
);
