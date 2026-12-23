import type { Lang, TFunction } from './i18n';
import { translateServerMessage } from './serverMessages';

export type UiMessage =
  | { key: string; vars?: Record<string, string | number> }
  | { server: string }
  | { parts: UiMessage[]; sep?: string };

export function uiKey(key: string, vars?: Record<string, string | number>): UiMessage {
  return vars ? { key, vars } : { key };
}

export function uiServer(
  message: string | null | undefined,
  fallbackKey: string,
  vars?: Record<string, string | number>,
): UiMessage {
  return message ? { server: message } : uiKey(fallbackKey, vars);
}

export function renderUiMessage(message: UiMessage, lang: Lang, t: TFunction): string {
  if ('key' in message) return t(message.key, message.vars);
  if ('server' in message) return translateServerMessage(t(message.server), lang);
  return message.parts.map((part) => renderUiMessage(part, lang, t)).join(message.sep ?? ' ');
}
