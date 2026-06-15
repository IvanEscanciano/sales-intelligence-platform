import { Component, Input, OnInit, OnChanges, SimpleChanges, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';

@Component({
  selector: 'app-correos',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './correos.component.html',
  styleUrl: './correos.component.css'
})
export class CorreosComponent implements OnInit, OnChanges {
  // Recibimos el lead seleccionado desde el componente padre
  @Input() lead: any | null = null;

  // Lista de correos simulada basada en el modelo real de tu aplicación
  emailsList: any[] = [];
  selectedEmail: any | null = null;

  // Contadores dinámicos para las pestañas superiores
  totalCount = 0;
  sentCount = 0;
  receivedCount = 0;

  constructor(private cdRef: ChangeDetectorRef) {}

  ngOnInit(): void {
    if (this.lead) {
      this.generateEmails(this.lead);
    }
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['lead'] && changes['lead'].currentValue) {
      this.generateEmails(changes['lead'].currentValue);
    }
  }

  /**
   * Genera el historial de correos de forma dinámica cruzando los datos 
   * de las columnas planas de tu base de datos (name, email) y los metadatos.
   */
  private generateEmails(leadData: any): void {
    const clientEmail = leadData.email || 'maria.perez@email.com';
    const clientName = leadData.name || 'María';

    this.emailsList = [
      {
        id: 1,
        from: 'info@salesintelligenceplatform.es',
        to: clientEmail,
        cc: 'rafael.alvarez@salesintelligenceplatform.es',
        subject: 'Información sobre ciclos SalesIntelligencePlatform',
        date: '27/05/2024 10:03',
        preview: `Hola ${clientName}, aquí tienes la información solicitada sobre el ciclo...`,
        body: `Hola ${clientName},<br><br>Gracias por tu interés en la oferta de <strong>SalesIntelligencePlatform</strong>.<br><br>Te adjuntamos toda la información solicitada:<br><ul><li>Plan de estudios</li><li>Salidas profesionales</li><li>Opciones de financiación</li><li>Becas disponibles</li></ul>Quedamos a tu disposición para cualquier duda.<br><br>Un saludo,<br><strong>Equipo SalesIntelligencePlatform</strong>`,
        type: 'sent',
        priority: 'Normal',
        folder: 'Enviados',
        tags: ['SalesIntelligencePlatform', 'Información'],
        attachments: [
          { name: 'Plan_estudios_DAM.pdf', size: '1.2 MB' },
          { name: 'Salidas_profesionales.pdf', size: '890 KB' },
          { name: 'Financiacion_DAM.pdf', size: '1.1 MB' },
          { name: 'Becas_disponibles.pdf', size: '950 KB' }
        ]
      },
      {
        id: 2,
        from: clientEmail,
        to: 'info@salesintelligenceplatform.es',
        cc: '',
        subject: 'Re: Información sobre ciclos SalesIntelligencePlatform',
        date: '27/05/2024 11:18',
        preview: 'Muchas gracias por la información, me gustaría saber más...',
        body: `Hola, muchas gracias por la información. Me ha quedado muy claro. Una pregunta, ¿me podríais confirmar cuáles son los plazos para solicitar la beca de financiación que mencionáis? Gracias.`,
        type: 'received',
        priority: 'Alta',
        folder: 'Recibidos',
        tags: ['SalesIntelligencePlatform'],
        attachments: []
      },
      {
        id: 3,
        from: 'info@salesintelligenceplatform.es',
        to: clientEmail,
        cc: '',
        subject: 'Opciones de financiación y becas',
        date: '26/05/2024 16:45',
        preview: `Hola ${clientName}, te envío las opciones de financiación y becas disponibles...`,
        body: `Hola ${clientName}, te adjunto el documento detallado con las cuotas mensuales sin intereses y los requisitos para el acceso a las becas oficiales de este año.`,
        type: 'sent',
        priority: 'Normal',
        folder: 'Enviados',
        tags: ['Información'],
        attachments: [{ name: 'Plan_Financiacion.pdf', size: '1.4 MB' }]
      }
    ];

    // Actualizamos contadores
    this.totalCount = this.emailsList.length;
    this.sentCount = this.emailsList.filter(e => e.type === 'sent').length;
    this.receivedCount = this.emailsList.filter(e => e.type === 'received').length;

    // Seleccionamos el primer email por defecto de la lista
    if (this.emailsList.length > 0) {
      this.selectedEmail = this.emailsList[0];
    }
    
    this.cdRef.detectChanges();
  }

  selectEmail(email: any): void {
    this.selectedEmail = email;
  }
}
