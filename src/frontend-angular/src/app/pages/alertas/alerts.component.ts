import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { Router, RouterModule } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { AuthService } from '../../core/services/auth.service';
import { AppLanguage, PreferencesService } from '../../core/services/preferences.service';

interface AlertTask {
  id: string;
  lead_id: string;
  type?: string;
  title?: string;
  description?: string;
  scheduled_at?: string;
  priority?: string;
  lead_name?: string;
  email?: string;
  phone?: string;
  assigned_to?: string;
  assigned_to_name?: string;
}

interface AlertLead {
  id: string;
  display_name?: string;
  email?: string;
  phone?: string;
  status?: string;
  priority?: string;
  updated_at?: string;
  last_activity_at?: string;
  created_at?: string;
  course_interests?: string[];
  assigned_to?: string;
  assigned_to_name?: string;
}

interface AlertSummary {
  overdue_tasks?: number;
  today_tasks?: number;
  upcoming_tasks?: number;
  unassigned_leads?: number;
  in_progress_leads?: number;
  seguimiento_leads?: number;
  paused_leads?: number;
  converted_leads?: number;
  stale_leads?: number;
}

interface AlertCenter {
  summary: AlertSummary;
  overdue_tasks: AlertTask[];
  today_tasks: AlertTask[];
  upcoming_tasks: AlertTask[];
  unassigned_leads: AlertLead[];
  in_progress_leads: AlertLead[];
  seguimiento_leads: AlertLead[];
  paused_leads: AlertLead[];
  converted_leads: AlertLead[];
  stale_leads: AlertLead[];
}

@Component({
  selector: 'app-alerts',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './alerts.component.html',
  styleUrl: './alerts.component.css',
})
export class AlertsComponent implements OnInit {
  private apiUrl = 'http://localhost:8000';

  data: AlertCenter | null = null;
  loading = false;
  error = '';
  idiomaActual: AppLanguage = 'es';

  private translations: Record<AppLanguage, Record<string, string>> = {
    es: {
      title: 'Alertas comerciales',
      intro: 'Prioriza seguimientos, clientes sin asignar y oportunidades que llevan demasiado tiempo sin movimiento.',
      refresh: 'Actualizar',
      loading: 'Cargando alertas...',
      load_error: 'No se pudieron cargar las alertas.',
      overdue_tasks: 'Tareas vencidas',
      today_tasks: 'Para hoy',
      next_7: 'Proximos 7 dias',
      unassigned: 'Sin asignar',
      assigned: 'En gestion',
      seguimiento: 'En seguimiento',
      paused: 'Paralizadas',
      converted: 'Realizadas',
      stale: 'Sin movimiento',
      today: 'Hoy',
      upcoming: 'Proximas acciones',
      new_unassigned: 'Clientes nuevos sin asignar',
      in_gestion: 'Clientes en progreso',
      seguimiento_clients: 'Clientes en seguimiento',
      paused_clients: 'Clientes paralizados',
      converted_clients: 'Ventas realizadas',
      stale_48h: 'Sin movimiento 48h',
      empty_overdue: 'No hay tareas vencidas.',
      empty_today: 'No hay tareas programadas para hoy.',
      empty_upcoming: 'No hay proximas acciones en la semana.',
      empty_unassigned: 'No hay clientes nuevos sin asignar.',
      empty_assigned: 'No hay clientes en progreso.',
      empty_seguimiento: 'No hay clientes en seguimiento.',
      empty_paused: 'No hay clientes paralizados.',
      empty_converted: 'No hay ventas realizadas.',
      empty_stale: 'No hay clientes estancados.',
      task_fallback: 'Seguimiento pendiente',
      client_fallback: 'Cliente sin nombre',
      no_name: 'Sin nombre',
      created: 'Creado',
      last_activity: 'Ultima actividad',
      no_date: 'Sin fecha',
      no_course: 'Sin curso',
      new_status: 'Cliente nuevo',
      in_progress_status: 'En progreso',
      hot_status: 'Seguimiento',
      lost_status: 'Paralizada',
      converted_status: 'Venta realizada',
      finalized_status: 'Venta finalizada',
      no_status: 'Sin estado',
    },
    en: {
      title: 'Sales Alerts',
      intro: 'Prioritize follow-ups, unassigned clients and opportunities that have been idle too long.',
      refresh: 'Refresh',
      loading: 'Loading alerts...',
      load_error: 'Alerts could not be loaded.',
      overdue_tasks: 'Overdue tasks',
      today_tasks: 'Due today',
      next_7: 'Next 7 days',
      unassigned: 'Unassigned',
      assigned: 'In progress',
      seguimiento: 'Follow-up',
      paused: 'Paused',
      converted: 'Completed',
      stale: 'No movement',
      today: 'Today',
      upcoming: 'Upcoming actions',
      new_unassigned: 'New unassigned clients',
      in_gestion: 'Clients in progress',
      seguimiento_clients: 'Clients in follow-up',
      paused_clients: 'Paused clients',
      converted_clients: 'Completed sales',
      stale_48h: 'No movement 48h',
      empty_overdue: 'There are no overdue tasks.',
      empty_today: 'There are no tasks scheduled for today.',
      empty_upcoming: 'There are no upcoming actions this week.',
      empty_unassigned: 'There are no new unassigned clients.',
      empty_assigned: 'There are no clients in progress.',
      empty_seguimiento: 'There are no clients in follow-up.',
      empty_paused: 'There are no paused clients.',
      empty_converted: 'There are no completed sales.',
      empty_stale: 'There are no stalled clients.',
      task_fallback: 'Pending follow-up',
      client_fallback: 'Unnamed client',
      no_name: 'No name',
      created: 'Created',
      last_activity: 'Last activity',
      no_date: 'No date',
      no_course: 'No course',
      new_status: 'New client',
      in_progress_status: 'In progress',
      hot_status: 'Follow-up',
      lost_status: 'Paused',
      converted_status: 'Sale completed',
      finalized_status: 'Sale finalized',
      no_status: 'No status',
    },
  };

  constructor(
    private http: HttpClient,
    private auth: AuthService,
    private router: Router,
    private cdr: ChangeDetectorRef,
    private preferences: PreferencesService
  ) {}

  ngOnInit(): void {
    this.idiomaActual = this.preferences.language;
    this.preferences.language$.subscribe(language => {
      this.idiomaActual = language;
      this.cdr.markForCheck();
    });
    this.loadAlerts();
  }

  t(key: string): string {
    return this.translations[this.idiomaActual][key] || key;
  }

  loadAlerts(): void {
    this.loading = true;
    this.error = '';
    const userId = this.auth.currentUser?.id;
    const url = userId
      ? `${this.apiUrl}/dashboard/alert-center?user_id=${encodeURIComponent(userId)}`
      : `${this.apiUrl}/dashboard/alert-center`;

    this.http.get<AlertCenter>(url).subscribe({
      next: (data) => {
        this.data = data;
        this.loading = false;
        this.cdr.detectChanges();
      },
      error: (err) => {
        this.error = err?.error?.detail || this.t('load_error');
        this.loading = false;
        this.cdr.detectChanges();
      },
    });
  }

  openLead(leadId: string | undefined, tab = 'resumen'): void {
    if (!leadId) return;
    this.router.navigate(['/ventas', leadId], { queryParams: { tab } });
  }

  openUnassigned(): void {
    this.router.navigate(['/ventas'], { queryParams: { tab: 'new', assigned: 'none' } });
  }

  formatFecha(value?: string): string {
    if (!value) return this.t('no_date');
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return this.t('no_date');
    return date.toLocaleString(this.idiomaActual === 'en' ? 'en-US' : 'es-ES', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  }

  getStatusLabel(status?: string): string {
    const labels: Record<string, string> = {
      new: this.t('new_status'),
      in_progress: this.t('in_progress_status'),
      hot: this.t('hot_status'),
      lost: this.t('lost_status'),
      converted: this.t('converted_status'),
      finalized: this.t('finalized_status'),
    };
    return labels[status || ''] || this.t('no_status');
  }

  getCourseLabels(lead: AlertLead): string {
    const labels: Record<string, string> = {
      dam: 'DAM',
      administracion_finanzas: this.idiomaActual === 'en' ? 'Administration and Finance' : 'Administracion y Finanzas',
      asistente_bucodental: this.idiomaActual === 'en' ? 'Dental Assistant' : 'Asistente Bucodental',
    };
    const courses = (lead.course_interests || [])
      .filter(course => labels[course])
      .map(course => labels[course]);
    return courses.length ? courses.join(' / ') : this.t('no_course');
  }

  trackById(_: number, item: { id?: string; lead_id?: string }): string {
    return item.id || item.lead_id || String(_);
  }

  /** Nombre del comercial asignado, o "Sin asignar" si no hay. */
  getOwnerName(item: { assigned_to_name?: string }): string {
    return item?.assigned_to_name?.trim() || this.t('unassigned');
  }

  // Cache para mantener el mismo color en cada repintado.
  private ownerColorCache = new Map<string, string>();

  /**
   * Color identificativo y estable para cada comercial, generado automaticamente
   * a partir de su id (o nombre). Un comercial nuevo recibe su color sin configurar nada.
   * Sin comercial asignado -> gris neutro.
   */
  getOwnerColor(item: { assigned_to?: string; assigned_to_name?: string }): string {
    const key = item?.assigned_to || item?.assigned_to_name;
    if (!key) return '#94a3b8';
    const cached = this.ownerColorCache.get(key);
    if (cached) return cached;
    let hash = 0;
    for (let i = 0; i < key.length; i++) {
      hash = (key.charCodeAt(i) + ((hash << 5) - hash)) | 0;
    }
    const hue = Math.abs(hash) % 360;
    const color = `hsl(${hue}, 60%, 45%)`;
    this.ownerColorCache.set(key, color);
    return color;
  }
}
