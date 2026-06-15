import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { AuthService } from '../../core/services/auth.service';
import { Router, NavigationEnd } from '@angular/router';
import { filter } from 'rxjs/operators';
import { AppLanguage, PreferencesService } from '../../core/services/preferences.service';

type PageTitle = { titulo: string; subtitulo: string };

@Component({
  selector: 'app-topbar',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './topbar.component.html',
  styleUrls: ['./topbar.component.css']
})
export class TopbarComponent implements OnInit {
  isDarkMode = false;
  idiomaActual: AppLanguage = 'es';
  tituloPagina = 'Inicio';
  descPagina = '';

  private titulosMap: Record<AppLanguage, Record<string, PageTitle>> = {
    es: {
      '/inicio': { titulo: 'Inicio', subtitulo: '' },
      '/dashboard': { titulo: 'Inicio', subtitulo: '' },
      '/ventas': { titulo: 'Ventas', subtitulo: 'Gestiona todas tus ventas y su estado actual.' },
      '/conversation': { titulo: 'Conversaciones', subtitulo: 'Gestiona todas tus conversaciones con tus clientes desde un unico lugar.' },
      '/mail': { titulo: 'Correos', subtitulo: 'Gestiona todos los correos relacionados con tus ventas.' },
      '/stats': { titulo: 'Estadisticas', subtitulo: 'Visualiza el rendimiento de tus ventas y actividades.' },
      '/doc': { titulo: 'Documentacion', subtitulo: 'Centraliza y gestiona todos los documentos relacionados con tus ventas.' },
      '/profile': { titulo: 'Configuracion', subtitulo: 'Gestiona los ajustes principales de tu cuenta.' },
      '/alerts': { titulo: 'Alertas', subtitulo: 'Revisa seguimientos, clientes sin asignar y ventas que requieren accion.' },
    },
    en: {
      '/inicio': { titulo: 'Home', subtitulo: '' },
      '/dashboard': { titulo: 'Home', subtitulo: '' },
      '/ventas': { titulo: 'Sales', subtitulo: 'Manage every opportunity and its current status.' },
      '/conversation': { titulo: 'Conversations', subtitulo: 'Manage client conversations from one place.' },
      '/mail': { titulo: 'Email', subtitulo: 'Manage all sales-related emails.' },
      '/stats': { titulo: 'Statistics', subtitulo: 'Track sales and activity performance.' },
      '/doc': { titulo: 'Documentation', subtitulo: 'Centralize and manage sales documents.' },
      '/profile': { titulo: 'Settings', subtitulo: 'Manage your account preferences.' },
      '/alerts': { titulo: 'Alerts', subtitulo: 'Review follow-ups, unassigned clients and sales that need attention.' },
    },
  };

  constructor(
    public auth: AuthService,
    private router: Router,
    private preferences: PreferencesService
  ) { }

  ngOnInit(): void {
    this.idiomaActual = this.preferences.language;
    this.isDarkMode = this.preferences.theme === 'dark';
    this.preferences.init();
    this.actualizarTitulo(this.router.url);

    this.preferences.language$.subscribe(language => {
      this.idiomaActual = language;
      this.actualizarTitulo(this.router.url);
    });

    this.router.events.pipe(
      filter(event => event instanceof NavigationEnd)
    ).subscribe((event: any) => {
      this.actualizarTitulo(event.urlAfterRedirects || event.url);
    });
  }

  private actualizarTitulo(url: string): void {
    const urlLimpia = url.split('?')[0];
    const fallback: PageTitle = this.idiomaActual === 'en'
      ? { titulo: 'Home', subtitulo: '' }
      : { titulo: 'Inicio', subtitulo: '' };
    const info = this.titulosMap[this.idiomaActual][urlLimpia] || fallback;
    this.tituloPagina = info.titulo;
    this.descPagina = info.subtitulo;
  }

  toggleTheme(): void {
    this.isDarkMode = this.preferences.toggleTheme() === 'dark';
  }

  logout(): void {
    this.auth.logout().subscribe(() => this.router.navigate(['/login']));
  }
}
