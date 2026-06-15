import { Component, OnInit, ChangeDetectorRef, HostListener, ElementRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, RouterModule } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { LeadsService } from '../../../core/services/leads.service';
import { HistorialEventService } from '../../../core/services/historial-event.service';
import { Lead } from '../../../core/models/lead.model';
import { AuthService } from '../../../core/services/auth.service';
import { ConvComponent } from '../cliente-conv/conv.component';
import { DatosComponent } from '../cliente-datos/datos.component';
import { SegComponent } from '../cliente-seguimiento/seg.component';
import { HistorialComponent } from '../historial/historial.component';

type EditableField = 'status' | 'priority' | 'assigned_to' | 'course_interests';
type UserOption = { id: string; display_name: string; role?: string };

interface FollowUp {
  id: string;
  type: string;
  title: string;
  description?: string;
  scheduled_at?: string;
  completed_at?: string;
  status: string;
  priority?: string;
  assigned_to_name?: string;
  created_at?: string;
}

@Component({
  selector: 'app-cliente',
  standalone: true,
  imports: [CommonModule, RouterModule, FormsModule, ConvComponent, DatosComponent, SegComponent, HistorialComponent],
  templateUrl: './cliente.component.html',
  styleUrl: './cliente.component.css'
})
export class ClienteComponent implements OnInit {
  lead: Lead | null = null;
  tabActiva = 'resumen';

  users: UserOption[] = [];
  followUps: FollowUp[] = [];
  loadingFollowUps = false;
  editingField: EditableField | null = null;

  editValues = {
    status: '',
    priority: 'medium',
    assigned_to: '',
    course_interests: [] as string[],
  };

  private apiUrl = 'http://localhost:8000';
  private readonly validCourses = ['dam', 'administracion_finanzas', 'asistente_bucodental'];

  constructor(
    private route: ActivatedRoute,
    private leadsService: LeadsService,
    private http: HttpClient,
    private cdr: ChangeDetectorRef,
    private historialSvc: HistorialEventService,
    private elRef: ElementRef,
    private auth: AuthService
  ) {}

  ngOnInit(): void {
    this.route.queryParamMap.subscribe(params => {
      const tab = params.get('tab');
      if (tab && ['resumen', 'conversacion', 'datos', 'seguimiento', 'historial'].includes(tab)) {
        this.tabActiva = tab;
        this.cdr.detectChanges();
      }
    });

    const id = this.route.snapshot.paramMap.get('id');
    if (id) {
      this.leadsService.getLead(id).subscribe({
        next: (data) => {
          this.lead = data;
          this.syncEditValues();
          this.loadFollowUps(data.id || id);
          this.cdr.detectChanges();
        },
        error: (err) => console.error('Error cargando ficha:', err)
      });
    }
    this.loadUsers();
  }

  private loadUsers(): void {
    this.http.get<any[]>(`${this.apiUrl}/users/all`).subscribe({
      next: (data) => {
        this.users = this.normalizeUsers(data);
        this.cdr.detectChanges();
      },
      error: () => {
        this.http.get<any[]>(`${this.apiUrl}/auth/users/active`).subscribe({
          next: (data) => {
            this.users = this.normalizeUsers(data);
            this.cdr.detectChanges();
          },
          error: () => {
            this.users = [];
            this.cdr.detectChanges();
          }
        });
      }
    });
  }

  private normalizeUsers(data: any[] | null | undefined): UserOption[] {
    return (data || [])
      .filter(user => user?.id && user?.is_active !== false)
      .map(user => {
        const displayName = (user.display_name || [user.name, user.surname].filter(Boolean).join(' ') || user.email || 'Usuario').trim();
        return {
          id: user.id,
          display_name: displayName,
          role: user.role
        };
      });
  }

  private loadFollowUps(leadId: string): void {
    this.loadingFollowUps = true;
    this.http.get<FollowUp[]>(`${this.apiUrl}/leads/${leadId}/follow-ups`).subscribe({
      next: (data) => {
        this.followUps = data || [];
        this.loadingFollowUps = false;
        this.cdr.detectChanges();
      },
      error: () => {
        this.followUps = [];
        this.loadingFollowUps = false;
        this.cdr.detectChanges();
      }
    });
  }

  handleFollowUpsChanged(followUps: FollowUp[]): void {
    this.followUps = followUps || [];
    this.cdr.detectChanges();
  }

  handleLeadUpdated(updated: Lead): void {
    if (!updated) return;
    // Fusionar para conservar cualquier campo que el backend no devuelva en la respuesta
    this.lead = { ...this.lead!, ...updated };
    this.syncEditValues();
    this.cdr.detectChanges();
  }

  private syncEditValues(): void {
    if (!this.lead) return;
    this.editValues = {
      status: this.lead.status || 'new',
      priority: this.getPrioridadValue(this.lead),
      assigned_to: this.lead.assigned_to || '',
      course_interests: this.getCursoValues(this.lead).filter(course => course !== 'sin_curso'),
    };
  }

  startEdit(field: EditableField): void {
    this.editingField = field;
    this.cdr.detectChanges();
  }

  saveField(field: EditableField): void {
    if (!this.lead?.id) return;

    const payload: any = {};
    if (field === 'status') payload.status = this.editValues.status;
    if (field === 'priority') payload.priority = this.editValues.priority;
    if (field === 'assigned_to') payload.assigned_to = this.editValues.assigned_to || null;
    if (field === 'course_interests') payload.course_interests = this.editValues.course_interests;
    payload.performed_by = this.auth.currentUser?.id || null;

    const oldValues: any = {
      status: this.lead.status,
      priority: this.getPrioridadValue(this.lead),
      assigned_to: this.lead.assigned_to,
      course_interests: this.getCursoValues(this.lead),
    };

    // Usamos LeadsService.updateLead para que ademas se actualice la cache interna
    // del servicio; de lo contrario, al volver a entrar en la ficha getLead()
    // devolvia la version cacheada antigua y los cambios "desaparecian".
    this.leadsService.updateLead(this.lead.id, payload).subscribe({
      next: (updated) => {
        this.lead = { ...this.lead!, ...updated };
        this.syncEditValues();
        this.editingField = null;
        this.cdr.detectChanges();
      },
      error: () => {
        this.editingField = null;
        alert('Error al guardar el cambio.');
      }
    });
  }

  private recordFieldChange(field: EditableField, oldVal: any, newVal: any): void {
    const leadId = this.lead?.id;
    if (!leadId) return;
    const labels: Record<string, string> = {
      status: 'Estado', priority: 'Prioridad', assigned_to: 'Comercial asignado', course_interests: 'Curso de interés'
    };
    const formatVal = (v: any) => Array.isArray(v) ? v.join(', ') : (v || '—');
    this.historialSvc.addEvent({
      leadId,
      tipo: 'actualizacion',
      titulo: `${labels[field] || field} actualizado`,
      descripcion: `${labels[field] || field}: "${formatVal(oldVal)}" → "${formatVal(newVal)}"`,
      autor: 'Comercial',
    });
  }

  cancelEdit(): void {
    this.syncEditValues();
    this.editingField = null;
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: MouseEvent): void {
    if (!this.editingField) return;
    // Solo cerrar si el clic fue FUERA del componente
    if (this.elRef.nativeElement.contains(event.target as Node)) return;
    this.syncEditValues();
    this.editingField = null;
    this.cdr.detectChanges();
  }

  toggleCourseSelection(course: string, event?: Event): void {
    event?.stopPropagation();
    const selected = new Set(this.editValues.course_interests);
    if (selected.has(course)) selected.delete(course);
    else selected.add(course);
    this.editValues.course_interests = Array.from(selected);
    this.cdr.detectChanges();
  }

  isCourseSelected(course: string): boolean {
    return this.editValues.course_interests.includes(course);
  }

  cambiarTab(nuevaTab: string): void {
    this.tabActiva = nuevaTab;
    this.editingField = null; // cerrar cualquier edición abierta al cambiar de pestaña
    this.cdr.detectChanges();
  }

  getInitials(name: string | undefined): string {
    if (!name) return 'MP';
    return name.split(' ').map(n => n[0]).join('').toUpperCase().slice(0, 2);
  }

  getEstadoLabel(status: string | undefined): string {
    if (!status) return 'En progreso';
    const labels: Record<string, string> = {
      new: 'Cliente nuevo',
      in_progress: 'En progreso',
      hot: 'Seguimiento',
      lost: 'Paralizada',
      converted: 'Venta realizada',
      finalized: 'Venta finalizada',
    };
    return labels[status] || status;
  }

  getEstadoClass(status: string | undefined): string {
    if (!status) return 'estado-progreso';
    const classes: Record<string, string> = {
      new: 'estado-nueva',
      in_progress: 'estado-progreso',
      hot: 'estado-seguimiento',
      lost: 'estado-paralizada',
      converted: 'estado-realizada',
      finalized: 'estado-finalizada',
    };
    return classes[status] || '';
  }

  getEstadoDescripcion(status: string | undefined): string {
    const descriptions: Record<string, string> = {
      new: 'Cliente pendiente de primera gestion comercial.',
      in_progress: 'La venta esta siendo trabajada activamente.',
      hot: 'Hay un seguimiento activo pendiente.',
      lost: 'La venta esta paralizada o descartada.',
      converted: 'La venta se ha realizado correctamente.',
      finalized: 'La venta se ha archivado en el historial comercial.',
    };
    return descriptions[status || ''] || 'Estado comercial actualizado desde la ficha.';
  }

  getPrioridadValue(lead: Lead | null | undefined): string {
    const raw = String(lead?.priority || '').toLowerCase();
    if (['high', 'alta'].includes(raw)) return 'high';
    if (['medium', 'media', 'normal'].includes(raw)) return 'medium';
    if (['low', 'baja'].includes(raw)) return 'low';
    if (lead?.status === 'hot' || lead?.status === 'new') return 'high';
    if (lead?.status === 'in_progress') return 'medium';
    return 'low';
  }

  getPrioridadLabel(lead: Lead | null | undefined): string {
    const labels: Record<string, string> = { high: 'Alta', medium: 'Media', low: 'Baja' };
    return labels[this.getPrioridadValue(lead)] || 'Baja';
  }

  getPrioridadClass(lead: Lead | null | undefined): string {
    const classes: Record<string, string> = { high: 'text-high', medium: 'text-medium', low: 'text-low' };
    return classes[this.getPrioridadValue(lead)] || 'text-low';
  }

  getPrioridadDescripcion(lead: Lead | null | undefined): string {
    const value = this.getPrioridadValue(lead);
    if (value === 'high') return 'Conviene priorizar este contacto en las proximas acciones.';
    if (value === 'medium') return 'Requiere seguimiento normal dentro del ciclo comercial.';
    return 'Puede gestionarse sin urgencia inmediata.';
  }

  getCursoLabel(type: string | undefined): string {
    if (!type) return 'Sin curso';
    const labels: Record<string, string> = {
      dam: 'DAM',
      administracion_finanzas: 'Administracion y Finanzas',
      asistente_bucodental: 'Asistente Bucodental',
      sin_curso: 'Sin curso',
      identified: 'DAM',
      anonymous: 'Sin curso',
    };
    return labels[type] || type || 'Sin curso';
  }

  getCursoValues(lead: Lead | null | undefined): string[] {
    if (!lead) return ['sin_curso'];
    // Si course_interests es un array (aunque vacío), usarlo sin fallback a lead_type
    if (Array.isArray(lead.course_interests)) {
      const values = lead.course_interests.filter(v => this.validCourses.includes(v));
      return values.length > 0 ? Array.from(new Set(values)) : ['sin_curso'];
    }
    // Solo caer al lead_type cuando course_interests no está definido (datos legacy)
    if (lead.lead_type && this.validCourses.includes(lead.lead_type)) return [lead.lead_type];
    return ['sin_curso'];
  }

  getCursoBadge(type: string | undefined): string {
    if (!type) return 'curso-none';
    const classes: Record<string, string> = {
      dam: 'curso-dam',
      administracion_finanzas: 'curso-admin',
      asistente_bucodental: 'curso-bucodental',
      sin_curso: 'curso-none',
      identified: 'curso-dam',
      anonymous: 'curso-none',
    };
    return classes[type] || 'curso-none';
  }

  getInteresesPrincipales(): string[] {
    if (!this.lead) return ['Sin intereses detectados'];

    const items = new Set<string>();
    this.getCursoValues(this.lead)
      .filter(course => course !== 'sin_curso')
      .forEach(course => items.add(`Interes en ${this.getCursoLabel(course)}`));

    const metadata = this.lead.metadata || {};
    const subtopics = metadata?.interest_by_course?.course_subtopics || {};
    Object.values(subtopics).forEach((value: any) => {
      if (Array.isArray(value)) {
        value.forEach(topic => {
          if (topic) items.add(String(topic));
        });
      }
    });

    if (this.lead.total_messages) items.add(`${this.lead.total_messages} mensajes en conversaciones`);
    return items.size > 0 ? Array.from(items) : ['Sin intereses detectados'];
  }

  get followUpsPendientes(): FollowUp[] {
    const now = Date.now();
    return this.followUps
      .filter(fu => fu.status === 'pending' && this.toTime(fu.scheduled_at) >= now)
      .sort((a, b) => this.toTime(a.scheduled_at) - this.toTime(b.scheduled_at))
      .slice(0, 4);
  }

  get notasRapidas(): FollowUp[] {
    return this.followUps
      .filter(fu => fu.type === 'nota')
      .sort((a, b) => this.toTime(b.created_at || b.scheduled_at) - this.toTime(a.created_at || a.scheduled_at))
      .slice(0, 3);
  }

  get ultimaActividad(): FollowUp | null {
    return [...this.followUps]
      .sort((a, b) => this.toTime(b.completed_at || b.created_at || b.scheduled_at) - this.toTime(a.completed_at || a.created_at || a.scheduled_at))[0] || null;
  }

  private toTime(date?: string): number {
    return date ? new Date(date).getTime() : 0;
  }

  formatFecha(fecha?: string | null): string {
    if (!fecha) return 'Sin fecha';
    return new Date(fecha).toLocaleString('es-ES', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  }

  getSituacionResumen(): string {
    if (!this.lead) return 'Sin datos suficientes para generar el resumen.';

    const courses = this.getCursoValues(this.lead)
      .filter(course => course !== 'sin_curso')
      .map(course => this.getCursoLabel(course));
    const courseText = courses.length ? courses.join(' / ') : 'sin curso definido';
    const statusText = this.getEstadoLabel(this.lead.status).toLowerCase();
    const owner = this.getComercialNombre(this.lead.assigned_to);
    const messages = this.lead.total_messages || 0;
    const next = this.followUpsPendientes[0];
    const metadata = this.lead.metadata || {};
    const city = this.lead.city || metadata.provincia || 'sin ciudad indicada';
    const contact = metadata.metodo_contacto || 'contacto habitual no definido';

    const nextText = next
      ? `Proxima accion: ${next.title} (${this.formatFecha(next.scheduled_at)}).`
      : 'No hay acciones futuras pendientes registradas.';

    return `Cliente ${statusText}, interesado en ${courseText}, ubicado en ${city}. Comercial asignado: ${owner}. Conversacion con ${messages} mensaje(s) y preferencia de contacto: ${contact}. ${nextText}`;
  }

  getComercialNombre(assignedTo: string | null | undefined): string {
    if (!assignedTo) return 'Sin asignar';
    const user = this.users.find(u => u.id === assignedTo);
    return user?.display_name || 'Sin asignar';
  }
}
