import { Injectable } from '@angular/core';

export interface HistorialEvent {
  id: string;
  leadId: string;
  tipo: string;
  titulo: string;
  descripcion?: string;
  autor: string;
  fechaHora: string;
  detalles?: { etiqueta: string; valor: string }[];
}

const STORAGE_KEY = 'crm_historial_events';

@Injectable({ providedIn: 'root' })
export class HistorialEventService {

  private all: HistorialEvent[] = [];

  constructor() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      this.all = raw ? JSON.parse(raw) : [];
    } catch {
      this.all = [];
    }
  }

  addEvent(event: Omit<HistorialEvent, 'id' | 'fechaHora'>): void {
    const entry: HistorialEvent = {
      ...event,
      id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      fechaHora: new Date().toISOString(),
    };
    this.all = [entry, ...this.all];
    this.persist();
  }

  getEventsForLead(leadId: string): HistorialEvent[] {
    return this.all.filter(e => e.leadId === leadId);
  }

  private persist(): void {
    try {
      const capped = this.all.slice(0, 5000);
      localStorage.setItem(STORAGE_KEY, JSON.stringify(capped));
    } catch { /* storage full — ignore */ }
  }
}
