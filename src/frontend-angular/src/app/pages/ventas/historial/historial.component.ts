import { Component, Input, OnChanges, SimpleChanges, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { HttpClient } from '@angular/common/http';
import { HistorialEventService } from '../../../core/services/historial-event.service';

interface ActividadHistorial {
  tipo: string;
  titulo: string;
  descripcion?: string;
  icono: string;
  claseIcono: string;
  detalles: { etiqueta: string; valor: string }[];
  fechaHora: string;
  autor: string;
  esSistema?: boolean;
  tagBadge?: string;
  _rawDate?: string;
}

// Mapa de tipo de evento → icono y clase CSS
const TIPO_CONFIG: Record<string, { icono: string; claseIcono: string; titulo: string }> = {
  llamada:       { icono: '📞', claseIcono: 'bg-phone',  titulo: 'Llamada realizada' },
  nota:          { icono: '📝', claseIcono: 'bg-note',   titulo: 'Nota comercial añadida' },
  correo:        { icono: '✉️', claseIcono: 'bg-mail',   titulo: 'Correo enviado' },
  chatbot:       { icono: '💬', claseIcono: 'bg-chat',   titulo: 'Conversación con chatbot' },
  venta:         { icono: '✓',  claseIcono: 'bg-sale',   titulo: 'Venta creada' },
  actualizacion: { icono: '✏️', claseIcono: 'bg-update', titulo: 'Datos actualizados' },
  etiqueta:      { icono: '🏷️', claseIcono: 'bg-tag',    titulo: 'Etiqueta añadida' },
  tarea:         { icono: '📋', claseIcono: 'bg-task',   titulo: 'Tarea creada' },
  origen:        { icono: '🌐', claseIcono: 'bg-origin', titulo: 'Fuente de origen registrada' },
};

const SISTEMA_TIPOS = ['chatbot', 'venta', 'origen'];

@Component({
  selector: 'app-historial',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './historial.component.html',
  styleUrl: './historial.component.css'
})
export class HistorialComponent implements OnChanges {

  @Input() lead: any | null = null;
  @Input() active = false;

  public actividades: ActividadHistorial[] = [];
  public isLoading = false;
  public error = false;

  private apiUrl = 'http://localhost:8000';

  constructor(
    private http: HttpClient,
    private historialSvc: HistorialEventService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnChanges(changes: SimpleChanges): void {
    if ((changes['lead'] || changes['active']) && this.lead?.id && this.active) {
      this.loadHistorial(this.lead.id);
    }
  }

  private loadHistorial(leadId: string): void {
    this.isLoading = true;
    this.error = false;

    this.http.get<any[]>(`${this.apiUrl}/leads/${leadId}/interactions`).subscribe({
      next: (data) => {
        const fromBackend = (data || []).map(item => this.mapToActividad(item));
        const fromLocal = this.historialSvc.getEventsForLead(leadId).map(e => this.mapLocalEvent(e));
        this.actividades = [...fromLocal, ...fromBackend].sort((a, b) =>
          new Date(b._rawDate || 0).getTime() - new Date(a._rawDate || 0).getTime()
        );
        this.isLoading = false;
        this.cdr.detectChanges();
      },
      error: () => {
        const fromLocal = this.historialSvc.getEventsForLead(leadId).map(e => this.mapLocalEvent(e));
        this.actividades = fromLocal;
        this.isLoading = false;
        this.error = fromLocal.length === 0;
        this.cdr.detectChanges();
      }
    });
  }

  private mapLocalEvent(e: any): ActividadHistorial {
    const tipo = (e.tipo || 'actualizacion').toLowerCase();
    const config = TIPO_CONFIG[tipo] ?? { icono: '✏️', claseIcono: 'bg-update', titulo: e.titulo || tipo };
    return {
      tipo,
      titulo: e.titulo || config.titulo,
      descripcion: e.descripcion,
      icono: config.icono,
      claseIcono: config.claseIcono,
      detalles: e.detalles || [],
      fechaHora: e.fechaHora
        ? new Date(e.fechaHora).toLocaleString('es-ES', { dateStyle: 'short', timeStyle: 'short' })
        : '—',
      autor: e.autor || 'Comercial',
      esSistema: false,
      _rawDate: e.fechaHora,
    } as any;
  }

  private mapToActividad(item: any): ActividadHistorial {
    const tipo = (item.event_type || 'nota').toLowerCase();
    const config = TIPO_CONFIG[tipo] ?? { icono: '📌', claseIcono: 'bg-note', titulo: tipo };
    const meta = item.metadata || {};

    const detalles: { etiqueta: string; valor: string }[] = Array.isArray(meta.changes)
      ? meta.changes.map((change: any) => ({
          etiqueta: change.label || change.field || 'Cambio',
          valor: `${change.old ?? 'Sin dato'} -> ${change.new ?? 'Sin dato'}`,
        }))
      : Object.entries(meta)
          .filter(([k, v]) => k !== 'changes' && v !== null && v !== undefined && v !== '')
          .map(([k, v]) => ({ etiqueta: k, valor: String(v) }));

    return {
      tipo,
      titulo: config.titulo,
      descripcion: item.description || undefined,
      icono: config.icono,
      claseIcono: config.claseIcono,
      detalles,
      fechaHora: item.created_at
        ? new Date(item.created_at).toLocaleString('es-ES', { dateStyle: 'short', timeStyle: 'short' })
        : '—',
      autor: item.autor || 'Sistema',
      esSistema: SISTEMA_TIPOS.includes(tipo),
      tagBadge: meta['etiqueta'] || undefined,
      _rawDate: item.created_at,
    };
  }
}
