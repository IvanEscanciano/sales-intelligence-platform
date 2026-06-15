import { Injectable } from '@angular/core';
import { BehaviorSubject } from 'rxjs';

export type AppLanguage = 'es' | 'en';
export type AppTheme = 'light' | 'dark';

const LANGUAGE_KEY = 'app_language';
const LEGACY_LANGUAGE_KEY = 'language';
const THEME_KEY = 'theme';

@Injectable({ providedIn: 'root' })
export class PreferencesService {
  private languageSubject = new BehaviorSubject<AppLanguage>(this.readLanguage());

  language$ = this.languageSubject.asObservable();

  get language(): AppLanguage {
    return this.languageSubject.value;
  }

  get theme(): AppTheme {
    return localStorage.getItem(THEME_KEY) === 'dark' ? 'dark' : 'light';
  }

  init(): void {
    this.applyLanguage(this.language);
    // El widget de chat (/chat) comparte el mismo origen y localStorage que el
    // panel comercial, pero NO debe tener modo noche. Forzamos siempre claro alli.
    if (this.isChatWidget()) {
      this.applyTheme('light');
      return;
    }
    this.applyTheme(this.theme);
  }

  /** True cuando la app se esta ejecutando como el widget de chat publico. */
  isChatWidget(): boolean {
    return typeof window !== 'undefined' && window.location.pathname.startsWith('/chat');
  }

  setLanguage(language: string): void {
    const nextLanguage: AppLanguage = language === 'en' ? 'en' : 'es';
    localStorage.setItem(LANGUAGE_KEY, nextLanguage);
    localStorage.setItem(LEGACY_LANGUAGE_KEY, nextLanguage);
    this.applyLanguage(nextLanguage);
    this.languageSubject.next(nextLanguage);
  }

  setTheme(theme: AppTheme): void {
    localStorage.setItem(THEME_KEY, theme);
    this.applyTheme(theme);
  }

  toggleTheme(): AppTheme {
    const nextTheme: AppTheme = this.theme === 'dark' ? 'light' : 'dark';
    this.setTheme(nextTheme);
    return nextTheme;
  }

  applyTheme(theme: AppTheme): void {
    const dark = theme === 'dark' && !this.isChatWidget();
    document.body.classList.toggle('dark-theme', dark);
  }

  private readLanguage(): AppLanguage {
    const stored = localStorage.getItem(LANGUAGE_KEY) || localStorage.getItem(LEGACY_LANGUAGE_KEY);
    return stored === 'en' ? 'en' : 'es';
  }

  private applyLanguage(language: AppLanguage): void {
    document.documentElement.lang = language;
  }
}
