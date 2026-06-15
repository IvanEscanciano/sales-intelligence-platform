import { Component, Input, Output, EventEmitter, OnChanges, SimpleChanges, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { HistorialEventService } from '../../../core/services/historial-event.service';
import { AuthService } from '../../../core/services/auth.service';

interface FollowUp {
  id: string;
  type: string;
  title: string;
  description?: string;
  scheduled_at: string;
  completed_at?: string;
  status: string;
  priority: string;
  assigned_to_name?: string;
  created_at?: string;
}

const TIPO_ICONO: Record<string, string> = {
  llamada: 'TEL',
  reunion: 'CAL',
  correo: 'MAIL',
  tarea: 'TASK',
  nota: 'NOTE',
};

const PRIORIDAD_CLASE: Record<string, string> = {
  baja: 'low',
  normal: 'normal',
  alta: 'high',
  urgente: 'urgent',
};

@Component({
  selector: 'app-seg',
  standalone: true,
  imports: [CommonModule, RouterModule, FormsModule],
  templateUrl: './seg.component.html',
  styleUrl: './seg.component.css'
})
export class SegComponent implements OnChanges {

  @Input() lead: any | null = null;
  @Output() followUpsChanged = new EventEmitter<FollowUp[]>();

  followUps: FollowUp[] = [];
  isLoading = false;
  error = false;

  mostrarFormulario = false;
  editingFollowUpId: string | null = null;
  savingFollowUp = false;
  nuevoSeguimiento = {
    type: 'llamada',
    title: '',
    description: '',
    scheduled_at: '',
    priority: 'normal',
  };

  private apiUrl = 'http://localhost:8000';

  constructor(
    private http: HttpClient,
    private cdRef: ChangeDetectorRef,
    private historialSvc: HistorialEventService,
    private auth: AuthService
  ) {}

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['lead'] && this.lead?.id) {
      this.loadSeguimientoData(this.lead.id);
    }
  }

  private loadSeguimientoData(leadId: string): void {
    this.isLoading = true;
    this.error = false;

    this.http.get<FollowUp[]>(`${this.apiUrl}/leads/${leadId}/follow-ups`).subscribe({
      next: (data) => {
        this.followUps = data || [];
        this.followUpsChanged.emit(this.followUps);
        this.isLoading = false;
        this.cdRef.detectChanges();
      },
      error: () => {
        this.error = true;
        this.isLoading = false;
        this.cdRef.detectChanges();
      }
    });
  }

  get followUpsPendientes(): FollowUp[] {
    return this.followUps.filter(fu => fu.status === 'pending');
  }

  followUpsPorTipo(tipo: string): FollowUp[] {
    return this.followUps.filter(fu => fu.type === tipo);
  }

  abrirNuevoSeguimiento(type = 'llamada'): void {
    this.editingFollowUpId = null;
    this.nuevoSeguimiento = {
      type,
      title: '',
      description: '',
      scheduled_at: this.toDatetimeLocal(new Date().toISOString()),
      priority: 'normal',
    };
    this.mostrarFormulario = true;
    this.cdRef.detectChanges();
  }

  editarSeguimiento(fu: FollowUp): void {
    this.editingFollowUpId = fu.id;
    this.nuevoSeguimiento = {
      type: fu.type || 'llamada',
      title: fu.title || '',
      description: fu.description || '',
      scheduled_at: this.toDatetimeLocal(fu.scheduled_at || fu.created_at || new Date().toISOString()),
      priority: fu.priority || 'normal',
    };
    this.mostrarFormulario = true;
    this.cdRef.detectChanges();
  }

  cancelarFormulario(): void {
    this.mostrarFormulario = false;
    this.editingFollowUpId = null;
    this.savingFollowUp = false;
    this.nuevoSeguimiento = { type: 'llamada', title: '', description: '', scheduled_at: '', priority: 'normal' };
    this.cdRef.detectChanges();
  }

  crearSeguimiento(): void {
    if (!this.lead?.id || !this.nuevoSeguimiento.title || !this.nuevoSeguimiento.scheduled_at) return;

    this.savingFollowUp = true;

    const payload = {
      ...this.nuevoSeguimiento,
      performed_by: this.auth.currentUser?.id || null,
    };

    const request$ = this.editingFollowUpId
      ? this.http.patch<any>(`${this.apiUrl}/follow-ups/${this.editingFollowUpId}`, payload)
      : this.http.post<any>(`${this.apiUrl}/leads/${this.lead.id}/follow-ups`, payload);

    request$.subscribe({
      next: () => {
        this.cancelarFormulario();
        this.loadSeguimientoData(this.lead.id);
      },
      error: () => {
        this.savingFollowUp = false;
        alert(this.editingFollowUpId ? 'Error al guardar el seguimiento.' : 'Error al crear el seguimiento.');
      }
    });
  }

  completarSeguimiento(id: string): void {
    if (!this.lead?.id) return;

    this.http.patch<any>(`${this.apiUrl}/follow-ups/${id}/complete`, { performed_by: this.auth.currentUser?.id || null }).subscribe({
      next: () => this.loadSeguimientoData(this.lead.id),
      error: () => alert('Error al completar el seguimiento.')
    });
  }

  eliminarSeguimiento(fu: FollowUp): void {
    if (!this.lead?.id) return;
    if (!confirm(`Eliminar "${fu.title}"?`)) return;

    this.http.delete<any>(`${this.apiUrl}/follow-ups/${fu.id}`).subscribe({
      next: () => this.loadSeguimientoData(this.lead.id),
      error: () => alert('Error al eliminar el seguimiento.')
    });
  }

  getIcono(type: string): string {
    return TIPO_ICONO[type] ?? 'ACT';
  }

  getPrioridadClase(priority: string): string {
    return PRIORIDAD_CLASE[priority] ?? 'normal';
  }

  formatFecha(fecha?: string | null): string {
    if (!fecha) return '-';
    return new Date(fecha).toLocaleString('es-ES', {
      day: '2-digit',
      month: 'short',
      year: 'numeric',
    });
  }

  private toDatetimeLocal(value?: string | null): string {
    if (!value) return '';
    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return value.slice(0, 16);
    const local = new Date(date.getTime() - date.getTimezoneOffset() * 60000);
    return local.toISOString().slice(0, 16);
  }
}
