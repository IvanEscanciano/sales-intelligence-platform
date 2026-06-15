import { Component, Input, Output, EventEmitter, OnInit, OnChanges, SimpleChanges, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormBuilder, FormGroup, FormsModule, ReactiveFormsModule, Validators } from '@angular/forms';
import { LeadsService } from '../../../core/services/leads.service';
import { HistorialEventService } from '../../../core/services/historial-event.service';
import { AuthService } from '../../../core/services/auth.service';

@Component({
  selector: 'app-datos',
  standalone: true,
  imports: [CommonModule, ReactiveFormsModule, FormsModule],
  templateUrl: './datos.component.html',
  styleUrl: './datos.component.css'
})
export class DatosComponent implements OnInit, OnChanges {
  @Input() lead: any | null = null;
  @Output() leadUpdated = new EventEmitter<any>();

  clientForm!: FormGroup;
  tags: string[] = [];
  isEditing = false;
  isEditingObs = false;
  isEditingInfo = false;
  isSaving = false;
  isSavingObs = false;
  isSavingInfo = false;
  saveError = '';
  saveSuccess = false;
  newTagInput = '';
  showTagInput = false;
  showConsentModal = false;

  constructor(
    private fb: FormBuilder,
    private cdRef: ChangeDetectorRef,
    private leadsService: LeadsService,
    private historialSvc: HistorialEventService,
    private auth: AuthService
  ) {
    this.createBlankForm();
  }

  ngOnInit(): void {
    if (this.lead) this.populateFormWithData(this.lead);
    this.disableForm();
  }

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['lead'] && changes['lead'].currentValue) {
      this.populateFormWithData(changes['lead'].currentValue);
      if (!this.isEditing) this.disableForm();
    }
  }

  getInitials(name: string): string {
    if (!name) return '?';
    const parts = name.trim().split(' ');
    if (parts.length === 1) return parts[0].charAt(0).toUpperCase();
    return (parts[0].charAt(0) + parts[parts.length - 1].charAt(0)).toUpperCase();
  }

  printConsent(): void {
    window.print();
  }

  startEditing(): void {
    this.isEditing = true;
    this.saveSuccess = false;
    this.saveError = '';
    this.enableForm();
  }

  cancelEditing(): void {
    this.isEditing = false;
    this.saveError = '';
    if (this.lead) this.populateFormWithData(this.lead);
    this.disableForm();
  }

  startEditingObs(): void {
    this.isEditingObs = true;
    this.clientForm.get('observaciones')?.enable();
  }

  cancelEditingObs(): void {
    this.isEditingObs = false;
    if (this.lead) this.clientForm.patchValue({ observaciones: this.lead.metadata?.observaciones || '' });
    if (!this.isEditing) this.clientForm.get('observaciones')?.disable();
  }

  saveObs(): void {
    if (!this.lead?.id) return;
    this.isSavingObs = true;
    const payload: any = {
      performed_by: this.auth.currentUser?.id || null,
      metadata: { ...(this.lead.metadata || {}), observaciones: this.clientForm.get('observaciones')?.value || '' }
    };
    this.leadsService.updateLead(this.lead.id, payload).subscribe({
      next: (updated) => {
        this.lead = updated;
        this.leadUpdated.emit(updated);
        this.isEditingObs = false;
        this.isSavingObs = false;
        if (!this.isEditing) this.clientForm.get('observaciones')?.disable();
        this.cdRef.detectChanges();
      },
      error: () => { this.isSavingObs = false; alert('Error al guardar observaciones.'); }
    });
  }

  startEditingInfo(): void {
    this.isEditingInfo = true;
    ['nivelDigitalizacion', 'financiacion', 'becas', 'situacionLaboral'].forEach(f => this.clientForm.get(f)?.enable());
  }

  cancelEditingInfo(): void {
    this.isEditingInfo = false;
    if (this.lead) {
      const m = this.lead.metadata || {};
      this.clientForm.patchValue({
        nivelDigitalizacion: m.nivel_digitalizacion || 'Alto',
        financiacion: Boolean(m.financiacion),
        becas: Boolean(m.becas),
        situacionLaboral: m.situacion_laboral || '',
      });
    }
    if (!this.isEditing) ['nivelDigitalizacion', 'financiacion', 'becas', 'situacionLaboral'].forEach(f => this.clientForm.get(f)?.disable());
  }

  saveInfo(): void {
    if (!this.lead?.id) return;
    this.isSavingInfo = true;
    const val = this.clientForm.value;
    const payload: any = {
      performed_by: this.auth.currentUser?.id || null,
      metadata: {
        ...(this.lead.metadata || {}),
        nivel_digitalizacion: val.nivelDigitalizacion,
        financiacion: val.financiacion,
        becas: val.becas,
        situacion_laboral: val.situacionLaboral,
      }
    };
    this.leadsService.updateLead(this.lead.id, payload).subscribe({
      next: (updated) => {
        this.lead = updated;
        this.leadUpdated.emit(updated);
        this.isEditingInfo = false;
        this.isSavingInfo = false;
        if (!this.isEditing) ['nivelDigitalizacion', 'financiacion', 'becas', 'situacionLaboral'].forEach(f => this.clientForm.get(f)?.disable());
        this.cdRef.detectChanges();
      },
      error: () => { this.isSavingInfo = false; alert('Error al guardar información adicional.'); }
    });
  }

  onSave(): void {
    if (!this.clientForm.valid || !this.lead?.id) return;

    this.isSaving = true;
    this.saveError = '';

    const val = this.clientForm.value;
    const payload: any = {
      display_name: val.nombreCompleto,
      phone: val.telefono,
      email: val.email,
      city: val.ciudad,
      status: this.lead.status,
      gdpr_consent: this.lead.gdpr_consent,
      performed_by: this.auth.currentUser?.id || null,
      metadata: {
        ...(this.lead.metadata || {}),
        provincia: val.provincia,
        documento_identidad: val.documentoIdentidad,
        direccion: val.direccion,
        codigo_postal: val.codigoPostal,
        fecha_nacimiento: val.fechaNacimiento,
        idioma_preferido: val.idiomaPreferido,
        horario_contacto: val.horarioContacto,
        metodo_contacto: val.metodoContacto,
        pais: val.pais,
        observaciones: val.observaciones,
        nivel_digitalizacion: val.nivelDigitalizacion,
        financiacion: val.financiacion,
        becas: val.becas,
        situacion_laboral: val.situacionLaboral,
        cesion_terceros: val.cesionTerceros,
        tags: this.tags,
      }
    };

    this.leadsService.updateLead(this.lead.id, payload).subscribe({
      next: (updated) => {
        this.lead = updated;
        this.leadUpdated.emit(updated);
        this.populateFormWithData(updated);
        this.isEditing = false;
        this.isSaving = false;
        this.saveSuccess = true;
        this.disableForm();
        this.cdRef.detectChanges();
        setTimeout(() => {
          this.saveSuccess = false;
          this.cdRef.detectChanges();
        }, 3000);
      },
      error: (err) => {
        console.error('Error guardando:', err);
        this.isSaving = false;
        this.saveError = 'Error al guardar los cambios. Intentalo de nuevo.';
        this.cdRef.detectChanges();
      }
    });
  }

  get isReadOnly(): boolean {
    return !this.isEditing;
  }

  addTag(): void {
    const tag = this.newTagInput.trim();
    if (tag && !this.tags.includes(tag)) {
      this.tags = [...this.tags, tag];
    }
    this.newTagInput = '';
    this.showTagInput = false;
  }

  removeTag(index: number): void {
    this.tags = this.tags.filter((_, i) => i !== index);
  }

  onTagKeyPress(event: KeyboardEvent): void {
    if (event.key === 'Enter') this.addTag();
    if (event.key === 'Escape') {
      this.showTagInput = false;
      this.newTagInput = '';
    }
  }

  openConsentModal(): void {
    this.showConsentModal = true;
  }

  closeConsentModal(): void {
    this.showConsentModal = false;
  }

  private enableForm(): void {
    this.clientForm.enable();
    this.cdRef.detectChanges();
  }

  private disableForm(): void {
    this.clientForm.disable();
    this.cdRef.detectChanges();
  }

  private createBlankForm(): void {
    this.clientForm = this.fb.group({
      nombreCompleto: ['', Validators.required],
      telefono: ['', Validators.required],
      email: ['', [Validators.required, Validators.email]],
      fechaNacimiento: [''],
      documentoIdentidad: [''],
      direccion: [''],
      codigoPostal: [''],
      ciudad: ['', Validators.required],
      provincia: [''],
      pais: ['Espana'],
      idiomaPreferido: ['Espanol'],
      horarioContacto: ['Mananas (09:00 - 13:00)'],
      metodoContacto: ['WhatsApp'],
      observaciones: [''],
      nivelDigitalizacion: ['Alto'],
      financiacion: [false],
      becas: [false],
      situacionLaboral: [''],
      cesionTerceros: [false],
    });
  }

  private populateFormWithData(leadData: any): void {
    if (!this.clientForm) return;

    const metadata = leadData.metadata || {};
    const nombreCompleto = `${leadData.name || ''} ${leadData.surname || ''}`.trim();

    this.clientForm.patchValue({
      nombreCompleto: nombreCompleto || leadData.display_name || 'Sin nombre',
      telefono: leadData.phone || '',
      email: leadData.email || '',
      ciudad: leadData.city || '',
      provincia: metadata.provincia || leadData.city || '',
      documentoIdentidad: metadata.documento_identidad || '',
      direccion: metadata.direccion || '',
      codigoPostal: metadata.codigo_postal || '',
      fechaNacimiento: metadata.fecha_nacimiento || '',
      idiomaPreferido: metadata.idioma_preferido || 'Espanol',
      horarioContacto: metadata.horario_contacto || 'Mananas (09:00 - 13:00)',
      metodoContacto: metadata.metodo_contacto || 'WhatsApp',
      pais: metadata.pais || 'Espana',
      observaciones: metadata.observaciones || '',
      nivelDigitalizacion: metadata.nivel_digitalizacion || 'Alto',
      financiacion: Boolean(metadata.financiacion),
      becas: Boolean(metadata.becas),
      situacionLaboral: metadata.situacion_laboral || '',
      cesionTerceros: Boolean(metadata.cesion_terceros),
    });

    this.tags = Array.isArray(metadata.tags)
      ? metadata.tags
      : ['SalesIntelligencePlatform', 'Orientacion academica', 'Financiacion'];

    this.cdRef.detectChanges();
  }
}
