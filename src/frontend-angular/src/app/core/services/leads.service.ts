import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, of, tap } from 'rxjs';
import { Lead } from '../models/lead.model';

@Injectable({ providedIn: 'root' })
export class LeadsService {
  private apiUrl = 'http://localhost:8000';

  // 1. AGREGA ESTA LÍNEA AQUÍ ARRIBA (Esto le dice a TS que la variable existe)
  private cachedLead: Lead | null = null;

  constructor(private http: HttpClient) {}

  getLeads(): Observable<Lead[]> {
    return this.http.get<Lead[]>(`${this.apiUrl}/leads`);
  }

  getLead(id: string): Observable<Lead> {
    // Si ya coincide con el que está en caché, lo devolvemos directo
    if (this.cachedLead && (this.cachedLead as any).id === id) {
      return of(this.cachedLead);
    }

    return this.http.get<Lead>(`${this.apiUrl}/leads/${id}`).pipe(
      tap(lead => this.cachedLead = lead)
    );
  }

  getLeadConversations(id: string): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/leads/${id}/conversations`);
  }

  getLeadChat(id: string): Observable<any[]> {
    return this.http.get<any[]>(`${this.apiUrl}/leads/${id}/chat`);
  }

  // 2. CORRIGE ESTA FUNCIÓN (Cambiamos 'anyLead' por 'any' o 'Lead')
  updateLeadInCache(updatedFields: Partial<any>): void {
    if (this.cachedLead) {
      this.cachedLead = { ...this.cachedLead, ...updatedFields };
    }
  }

  getPerfilUsuario(): Observable<any> {
  // Cambia URL por el endpoint real de tu backend que maneja el perfil de la sesión activa
  return this.http.get<any>(`${this.apiUrl}/usuarios/perfil`); 
}

/**
 * Actualiza los datos del comercial en la base de datos
 */
updatePerfilUsuario(datos: any): Observable<any> {
  return this.http.put<any>(`${this.apiUrl}/usuarios/perfil`, datos);
}

updateLead(id: string, fields: Partial<any>): Observable<any> {
  return this.http.patch<any>(`${this.apiUrl}/leads/${id}`, fields).pipe(
    tap(updated => this.cachedLead = updated)
  );
}

createLead(fields: Partial<any>): Observable<Lead> {
  return this.http.post<Lead>(`${this.apiUrl}/leads`, fields).pipe(
    tap(created => this.cachedLead = created)
  );
}

deleteLead(id: string): Observable<any> {
  if (this.cachedLead && (this.cachedLead as any).id === id) {
    this.cachedLead = null;
  }
  return this.http.delete<any>(`${this.apiUrl}/leads/${id}`);
}
}
