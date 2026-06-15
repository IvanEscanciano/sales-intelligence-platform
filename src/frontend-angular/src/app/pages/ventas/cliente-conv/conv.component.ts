import { Component, Input, OnInit, ChangeDetectorRef } from '@angular/core'; // <-- Importa ChangeDetectorRef
import { CommonModule } from '@angular/common';
import { LeadsService } from '../../../core/services/leads.service';
import { Lead } from '../../../core/models/lead.model';

@Component({
  selector: 'app-conv',
  standalone: true,
  imports: [CommonModule],
  templateUrl: './conv.component.html',
  styleUrl: './conv.component.css'
})
export class ConvComponent implements OnInit {
  @Input() lead: Lead | null = null;
  
  // Inicializamos explícitamente como null para saber cuándo está cargando vs cuándo está vacío
  conversations: any[] | null = null; 
  openConversations: Set<number> = new Set();

  // Inyectamos el cdRef en el constructor
  constructor(
    private leadsService: LeadsService,
    private cdRef: ChangeDetectorRef 
  ) {}

  ngOnInit(): void {
    if (this.lead && this.lead.id) {
      this.leadsService.getLeadChat(String(this.lead.id)).subscribe({
        next: (chats) => {
          this.conversations = chats || [];
          // ¡MAGIA! Le avisamos a Angular que pinte los datos YA, solucionando el bug del primer clic
          this.cdRef.detectChanges(); 
        },
        error: (err) => {
          console.error('Error cargando el historial de chatbot:', err);
          this.conversations = [];
          this.cdRef.detectChanges();
        }
      });
    } else {
      this.conversations = [];
    }
  }

  toggleConversation(index: number): void {
    if (this.openConversations.has(index)) {
      this.openConversations.delete(index);
    } else {
      this.openConversations.add(index);
    }
  }

  isOpen(index: number): boolean {
    return this.openConversations.has(index);
  }

  getCursoLabel(type: string | undefined): string {
    if (!type) return 'Sin curso';
    const m: Record<string, string> = {
      dam: 'DAM',
      administracion_finanzas: 'Administración y Finanzas',
      asistente_bucodental: 'Asistente Bucodental',
      sin_curso: 'Sin curso',
      identified: 'DAM',
      anonymous: 'Sin curso'
    };
    return m[type] || type || 'Sin curso';
  }

  getCursoValues(lead: Lead | null | undefined): string[] {
    if (!lead) return ['sin_curso'];

    const valid = ['dam', 'administracion_finanzas', 'asistente_bucodental'];
    const values = Array.isArray(lead.course_interests)
      ? lead.course_interests.filter(v => valid.includes(v))
      : [];

    if (values.length > 0) return Array.from(new Set(values));
    if (lead.lead_type && valid.includes(lead.lead_type)) return [lead.lead_type];

    return ['sin_curso'];
  }

  getCursoBadge(type: string | undefined): string {
    if (!type) return 'curso-none';
    const m: Record<string, string> = {
      dam: 'curso-dam',
      administracion_finanzas: 'curso-admin',
      asistente_bucodental: 'curso-bucodental',
      sin_curso: 'curso-none',
      identified: 'curso-dam',
      anonymous: 'curso-none'
    };
    return m[type] || 'curso-none';
  }
}
