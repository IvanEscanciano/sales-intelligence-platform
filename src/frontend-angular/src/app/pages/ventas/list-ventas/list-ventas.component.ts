import { Component, OnInit, ChangeDetectorRef, HostListener, ElementRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { ActivatedRoute, Router, RouterModule } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { LeadsService } from '../../../core/services/leads.service';
import { Lead } from '../../../core/models/lead.model';
import { AuthService } from '../../../core/services/auth.service';

type EditableField = 'lead_type' | 'status' | 'priority' | 'assigned_to';
type UserOption = { id: string; display_name: string; role?: string };

@Component({
  selector: 'app-leads-list',
  standalone: true,
  imports: [CommonModule, RouterModule, FormsModule],
  templateUrl: './list-ventas.component.html',
  styleUrl: './list-ventas.component.css'
})
export class ListVentasComponent implements OnInit {
  leads: Lead[] = [];
  filteredLeads: Lead[] = [];
  users: UserOption[] = [];

  selectedIds: Set<string> = new Set();
  activeTab = 'all';
  filterComercial = '';
  filterCurso = '';
  filterPrioridad = '';
  filterEstado = '';
  sortField = '';
  sortAsc = true;
  currentPage = 1;
  pageSize = 7;

  filterFechaDesde = '';
  filterFechaHasta = '';
  showFechaPanel = false;

  showAdvancedFilters = false;
  filterNombre = '';
  filterEmail = '';
  filterCiudad = '';
  filterMinMensajes = '';
  filterMaxMensajes = '';
  filterGdpr = '';

  editingCell: { leadId: string; field: EditableField } | null = null;
  savingCellKey: string | null = null;
  cellEditValues = {
    lead_type: '',
    course_interests: [] as string[],
    status: '',
    priority: '',
    assigned_to: ''
  };
  showNewLeadModal = false;
  creatingLead = false;
  newLead = {
    display_name: '',
    email: '',
    phone: '',
    city: '',
    status: 'new',
    priority: 'medium',
    assigned_to: '',
    course_interests: [] as string[],
  };

  private apiUrl = 'http://localhost:8000';

  constructor(
    private leadsService: LeadsService,
    private cdr: ChangeDetectorRef,
    private http: HttpClient,
    private route: ActivatedRoute,
    private router: Router,
    private elRef: ElementRef,
    private auth: AuthService
  ) {}

  ngOnInit() {
    this.loadUsers();

    this.route.queryParamMap.subscribe(params => {
      this.activeTab = this.normalizeTab(params.get('tab') || params.get('estado') || 'all');
      this.filterComercial = params.get('assigned') === 'none'
        ? '__unassigned'
        : (params.get('comercial') || '');
      this.applyFilters();
    });

    this.leadsService.getLeads().subscribe({
      next: (leads) => {
        this.leads = leads;
        this.applyFilters();
        this.cdr.detectChanges();
      },
      error: (err) => console.error(err)
    });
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

  deleteSelectedLeads(): void {
    const ids = Array.from(this.selectedIds);
    if (!ids.length) return;

    if (!confirm(`Eliminar ${ids.length} cliente${ids.length === 1 ? '' : 's'} seleccionado${ids.length === 1 ? '' : 's'}?`)) {
      return;
    }

    let completed = 0;

    ids.forEach(id => {
      this.leadsService.deleteLead(id).subscribe({
        next: () => {
          this.leads = this.leads.filter(lead => lead.id !== id);
          this.filteredLeads = this.filteredLeads.filter(lead => lead.id !== id);
          this.selectedIds.delete(id);
          completed += 1;
          if (completed === ids.length) {
            this.applyFilters(false);
            this.cdr.detectChanges();
          }
        },
        error: () => {
          completed += 1;
          if (completed === ids.length) {
            this.applyFilters(false);
            this.cdr.detectChanges();
            alert('No se pudieron eliminar todos los clientes seleccionados.');
          }
        }
      });
    });
  }

  private normalizeTab(tab: string): string {
    return ['all', 'new', 'in_progress', 'hot', 'lost', 'converted', 'finalized'].includes(tab) ? tab : 'all';
  }

  get paginatedLeads(): Lead[] {
    const start = (this.currentPage - 1) * this.pageSize;
    return this.filteredLeads.slice(start, start + this.pageSize);
  }

  setTab(tab: string) {
    this.activeTab = tab;
    this.currentPage = 1;
    this.applyFilters(false);
  }

  get activeLeadsCount(): number {
    return this.leads.filter(lead => this.isActiveLead(lead)).length;
  }

  countByStatus(status: string | undefined): number {
    if (!status) return 0;
    return this.leads.filter(l => l.status === status).length;
  }

  applyFilters(resetPage = true) {
    this.filteredLeads = this.leads.filter(lead => {
      if (lead.status === 'finalized' && this.activeTab !== 'finalized') return false;
      if (this.activeTab === 'all' && !this.isActiveLead(lead)) return false;
      if (this.activeTab !== 'all' && lead.status !== this.activeTab) return false;
      if (this.filterEstado && lead.status !== this.filterEstado) return false;
      if (this.filterCurso && !this.getCursoValues(lead).includes(this.filterCurso)) return false;

      const assignedTo = (lead as any).assigned_to || '';
      if (this.filterComercial === '__unassigned' && assignedTo) return false;
      if (this.filterComercial && this.filterComercial !== '__unassigned' && assignedTo !== this.filterComercial) return false;

      if (this.filterPrioridad && this.getPrioridadValue(lead) !== this.filterPrioridad) return false;

      if (this.filterFechaDesde && lead.created_at) {
        const desde = new Date(this.filterFechaDesde);
        const fecha = new Date(lead.created_at);
        if (fecha < desde) return false;
      }
      if (this.filterFechaHasta && lead.created_at) {
        const hasta = new Date(this.filterFechaHasta);
        hasta.setHours(23, 59, 59);
        const fecha = new Date(lead.created_at);
        if (fecha > hasta) return false;
      }
      if (this.filterNombre && !(lead.display_name || '').toLowerCase().includes(this.filterNombre.toLowerCase())) return false;
      if (this.filterEmail && !(lead.email || '').toLowerCase().includes(this.filterEmail.toLowerCase())) return false;
      if (this.filterCiudad && !(lead.city || '').toLowerCase().includes(this.filterCiudad.toLowerCase())) return false;
      if (this.filterMinMensajes && (lead.total_messages || 0) < +this.filterMinMensajes) return false;
      if (this.filterMaxMensajes && (lead.total_messages || 0) > +this.filterMaxMensajes) return false;
      if (this.filterGdpr === 'true' && !lead.gdpr_consent) return false;
      if (this.filterGdpr === 'false' && lead.gdpr_consent) return false;
      return true;
    });

    if (resetPage) this.currentPage = 1;
    this.cdr.detectChanges();
  }

  private isActiveLead(lead: Lead | null | undefined): boolean {
    return !!lead && lead.status !== 'finalized';
  }

  clearFilters() {
    this.filterComercial = '';
    this.filterCurso = '';
    this.filterPrioridad = '';
    this.filterEstado = '';
    this.filterFechaDesde = '';
    this.filterFechaHasta = '';
    this.filterNombre = '';
    this.filterEmail = '';
    this.filterCiudad = '';
    this.filterMinMensajes = '';
    this.filterMaxMensajes = '';
    this.filterGdpr = '';
    this.activeTab = 'all';
    this.filteredLeads = [...this.leads];
    this.currentPage = 1;
    this.showFechaPanel = false;
    this.showAdvancedFilters = false;
  }

  toggleFechaPanel() { this.showFechaPanel = !this.showFechaPanel; }
  applyFechaFilter() { this.showFechaPanel = false; this.applyFilters(); }

  getFechaLabel(): string {
    if (this.filterFechaDesde && this.filterFechaHasta) return `${this.filterFechaDesde} -> ${this.filterFechaHasta}`;
    if (this.filterFechaDesde) return `Desde ${this.filterFechaDesde}`;
    if (this.filterFechaHasta) return `Hasta ${this.filterFechaHasta}`;
    return 'Desde - Hasta';
  }

  hasFechaFilter(): boolean { return !!(this.filterFechaDesde || this.filterFechaHasta); }
  toggleAdvancedFilters() { this.showAdvancedFilters = !this.showAdvancedFilters; }

  getActiveAdvancedCount(): number {
    return [this.filterNombre, this.filterEmail, this.filterCiudad, this.filterMinMensajes, this.filterMaxMensajes, this.filterGdpr]
      .filter(Boolean).length;
  }

  openLead(lead: Lead, event?: Event): void {
    event?.stopPropagation();
    if (!lead.id) return;
    this.router.navigate(['/ventas', lead.id]);
  }

  openSeguimiento(lead: Lead, event?: Event): void {
    event?.stopPropagation();
    if (!lead.id) return;
    this.router.navigate(['/ventas', lead.id], { queryParams: { tab: 'seguimiento' } });
  }

  startCellEdit(lead: Lead, field: EditableField, event?: Event): void {
    event?.stopPropagation(); // evitar que otros handlers de la fila interfieran
    if (!lead.id) return;

    this.editingCell = { leadId: lead.id, field };
    const courses = this.getCursoValues(lead).filter(c => c !== 'sin_curso');
    this.cellEditValues = {
      lead_type: courses[0] || 'sin_curso',
      course_interests: courses,
      status: lead.status || 'new',
      priority: this.getPrioridadValue(lead),
      assigned_to: (lead as any).assigned_to || ''
    };
    this.cdr.detectChanges();
  }

  isEditing(lead: Lead, field: EditableField): boolean {
    return this.editingCell?.leadId === lead.id && this.editingCell?.field === field;
  }

  isSaving(lead: Lead, field: EditableField): boolean {
    return this.savingCellKey === `${lead.id}:${field}`;
  }

  saveCell(lead: Lead, field: EditableField, event?: Event): void {
    event?.stopPropagation();
    if (!lead.id) return;

    const payload: any = {};
    if (field === 'lead_type') payload.course_interests = this.cellEditValues.course_interests;
    if (field === 'status') payload.status = this.cellEditValues.status;
    if (field === 'priority') payload.priority = this.cellEditValues.priority;
    if (field === 'assigned_to') payload.assigned_to = this.cellEditValues.assigned_to || null;
    payload.performed_by = this.auth.currentUser?.id || null;

    this.savingCellKey = `${lead.id}:${field}`;
    this.leadsService.updateLead(lead.id, payload).subscribe({
      next: (updated) => {
        this.replaceLead(updated);
        this.editingCell = null;
        this.savingCellKey = null;
        this.applyFilters(false);
      },
      error: () => {
        this.savingCellKey = null;
        alert('Error al guardar el cambio.');
      }
    });
  }

  cancelCellEdit(event?: Event): void {
    event?.stopPropagation();
    this.editingCell = null;
  }

  @HostListener('document:click', ['$event'])
  onDocumentClick(event: MouseEvent): void {
    if (!this.editingCell) return;
    // Solo cerrar si el clic fue FUERA del componente
    if (this.elRef.nativeElement.contains(event.target as Node)) return;
    this.editingCell = null;
    this.cdr.detectChanges();
  }

  openNewLead(event?: Event): void {
    event?.stopPropagation();
    this.newLead = {
      display_name: '',
      email: '',
      phone: '',
      city: '',
      status: 'new',
      priority: 'medium',
      assigned_to: '',
      course_interests: [],
    };
    this.showNewLeadModal = true;
  }

  closeNewLead(): void {
    this.showNewLeadModal = false;
    this.creatingLead = false;
  }

  toggleNewLeadCourse(course: string, event?: Event): void {
    event?.stopPropagation();
    const selected = new Set(this.newLead.course_interests);
    if (selected.has(course)) selected.delete(course);
    else selected.add(course);
    this.newLead.course_interests = Array.from(selected);
  }

  isNewLeadCourseSelected(course: string): boolean {
    return this.newLead.course_interests.includes(course);
  }

  createNewLead(): void {
    if (this.creatingLead) return;

    if (!this.newLead.display_name.trim() && !this.newLead.email.trim()) {
      alert('Indica al menos nombre o email.');
      return;
    }

    this.creatingLead = true;
    const payload = {
      ...this.newLead,
      assigned_to: this.newLead.assigned_to || null,
      performed_by: this.auth.currentUser?.id || null,
    };

    this.leadsService.createLead(payload).subscribe({
      next: (created) => {
        this.leads = [created, ...this.leads];
        this.applyFilters(false);
        this.closeNewLead();
      },
      error: () => {
        this.creatingLead = false;
        alert('Error al crear el cliente.');
      }
    });
  }

  toggleCourseSelection(course: string, event?: Event): void {
    event?.stopPropagation();
    const selected = new Set(this.cellEditValues.course_interests);
    if (selected.has(course)) selected.delete(course);
    else selected.add(course);
    this.cellEditValues.course_interests = Array.from(selected);
    this.cdr.detectChanges();
  }

  isCourseSelected(course: string): boolean {
    return this.cellEditValues.course_interests.includes(course);
  }

  private replaceLead(updated: Lead): void {
    const replace = (lead: Lead) => lead.id === updated.id ? { ...lead, ...updated } : lead;
    this.leads = this.leads.map(replace);
    this.filteredLeads = this.filteredLeads.map(replace);
  }

  exportCSV() {
    const headers = [
      'Nombre', 'Email', 'Telefono', 'Ciudad', 'Provincia', 'Pais',
      'Documento Identidad', 'Direccion', 'Codigo Postal', 'Fecha Nacimiento',
      'Estado', 'Prioridad', 'Curso', 'Comercial Asignado', 'RGPD',
      'Nivel Digitalizacion', 'Financiacion', 'Becas', 'Situacion Laboral',
      'Horario Contacto', 'Metodo Contacto', 'Observaciones',
      'Conversaciones', 'Mensajes', 'Origen',
      'Fecha creacion', 'Ultima actualizacion'
    ];
    const rows = this.filteredLeads.map(lead => {
      const meta = (lead as any).metadata || {};
      return [
        lead.display_name || '',
        lead.email || '',
        lead.phone || '',
        lead.city || '',
        meta.provincia || '',
        meta.pais || 'Espana',
        meta.documento_identidad || '',
        meta.direccion || '',
        meta.codigo_postal || '',
        meta.fecha_nacimiento || '',
        this.getEstadoLabel(lead.status),
        this.getPrioridadLabelDisplay(lead),
        this.getCursoLabels(lead).join(' / '),
        this.getComercialNombre((lead as any).assigned_to),
        lead.gdpr_consent ? 'Consentido' : 'No consentido',
        meta.nivel_digitalizacion || '',
        meta.financiacion ? 'Si' : 'No',
        meta.becas ? 'Si' : 'No',
        meta.situacion_laboral || '',
        meta.horario_contacto || '',
        meta.metodo_contacto || '',
        meta.observaciones || '',
        lead.total_conversations || 0,
        lead.total_messages || 0,
        meta.origin || meta.origen || 'Chatbot Web',
        lead.created_at ? new Date(lead.created_at).toLocaleDateString('es-ES') : '',
        (lead.last_activity_at || lead.updated_at) ? new Date(lead.last_activity_at || lead.updated_at || '').toLocaleString('es-ES') : ''
      ];
    });
    const csvContent = [headers, ...rows].map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(',')).join('\n');
    const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `ventas_${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }

  sortBy(field: string) {
    if (this.sortField === field) this.sortAsc = !this.sortAsc;
    else {
      this.sortField = field;
      this.sortAsc = true;
    }

    const dir = this.sortAsc ? 1 : -1;
    this.filteredLeads = [...this.filteredLeads].sort((a, b) => {
      const va = this.getSortValue(a, field);
      const vb = this.getSortValue(b, field);
      if (typeof va === 'number' && typeof vb === 'number') {
        return (va - vb) * dir;
      }
      return String(va).localeCompare(String(vb), 'es', { sensitivity: 'base', numeric: true }) * dir;
    });
    this.cdr.detectChanges();
  }

  /** Valor comparable por columna (permite ordenar tambien las columnas derivadas). */
  private getSortValue(lead: any, field: string): string | number {
    switch (field) {
      case 'cliente':
        return (lead.display_name || '').toLowerCase();
      case 'seguimiento':
        // Severidad: primero las vencidas, luego pendientes, luego sin pendientes.
        return Number(lead.overdue_followups_count || 0) * 1000 + Number(lead.pending_followups_count || 0);
      case 'curso':
        return this.getCursoLabels(lead).join(', ').toLowerCase();
      case 'estado':
        return this.getEstadoLabel(lead.status).toLowerCase();
      case 'prioridad': {
        const rank: Record<string, number> = { high: 3, medium: 2, low: 1 };
        return rank[this.getPrioridadValue(lead)] || 0;
      }
      case 'comercial':
        return this.getComercialNombre(lead.assigned_to).toLowerCase();
      case 'actividad':
        return new Date(lead.last_activity_at || lead.updated_at || 0).getTime();
      case 'creacion':
        return new Date(lead.created_at || 0).getTime();
      default:
        return String(lead[field] ?? '').toLowerCase();
    }
  }

  toggleAll(event: any) {
    if (event.target.checked) this.paginatedLeads.forEach(lead => this.selectedIds.add(lead.id as any));
    else this.paginatedLeads.forEach(lead => this.selectedIds.delete(lead.id as any));
  }

  toggleSelect(id: any) {
    if (this.selectedIds.has(id)) this.selectedIds.delete(id);
    else this.selectedIds.add(id);
  }

  isSelected(id: any): boolean { return this.selectedIds.has(id); }
  allPageSelected(): boolean {
    return this.paginatedLeads.length > 0 && this.paginatedLeads.every(lead => this.isSelected(lead.id));
  }
  getTotalPages(): number { return Math.max(1, Math.ceil(this.filteredLeads.length / this.pageSize)); }

  goToPage(page: number) {
    if (page >= 1 && page <= this.getTotalPages()) this.currentPage = page;
  }

  getPageNumbers(): number[] {
    const total = this.getTotalPages();
    if (total <= 5) return Array.from({ length: total }, (_, i) => i + 1);
    const pages: number[] = [1];
    if (this.currentPage > 3) pages.push(-1);
    for (let i = Math.max(2, this.currentPage - 1); i <= Math.min(total - 1, this.currentPage + 1); i++) pages.push(i);
    if (this.currentPage < total - 2) pages.push(-1);
    pages.push(total);
    return pages;
  }

  min(a: number, b: number): number { return Math.min(a, b); }

  getEstadoLabel(status: string | undefined): string {
    if (!status) return 'Sin estado';
    const labels: Record<string, string> = {
      new: 'Cliente nuevo',
      in_progress: 'En progreso',
      hot: 'Seguimiento',
      lost: 'Paralizada',
      converted: 'Venta realizada',
      finalized: 'Venta finalizada'
    };
    return labels[status] || status;
  }

  getEstadoClass(status: string | undefined): string {
    if (!status) return '';
    const classes: Record<string, string> = {
      new: 'estado-nueva',
      in_progress: 'estado-progreso',
      hot: 'estado-seguimiento',
      lost: 'estado-paralizada',
      converted: 'estado-realizada',
      finalized: 'estado-finalizada'
    };
    return classes[status] || '';
  }

  getPrioridadValue(lead: Lead | null | undefined): string {
    const raw = String((lead as any)?.priority || '').toLowerCase();
    if (['high', 'alta'].includes(raw)) return 'high';
    if (['medium', 'media', 'normal'].includes(raw)) return 'medium';
    if (['low', 'baja'].includes(raw)) return 'low';

    if (lead?.status === 'hot' || lead?.status === 'new') return 'high';
    if (lead?.status === 'in_progress') return 'medium';
    return 'low';
  }

  getPrioridadLabelDisplay(lead: Lead | null | undefined): string {
    const labels: Record<string, string> = { high: 'Alta', medium: 'Media', low: 'Baja' };
    return labels[this.getPrioridadValue(lead)] || 'Baja';
  }

  getPrioridadClass(lead: Lead | null | undefined): string {
    const classes: Record<string, string> = { high: 'dot-alta', medium: 'dot-media', low: 'dot-baja' };
    return classes[this.getPrioridadValue(lead)] || 'dot-baja';
  }

  getCursoLabel(type: string | undefined): string {
    if (!type) return 'Sin curso';
    const labels: Record<string, string> = {
      dam: 'DAM',
      administracion_finanzas: 'Administracion y Finanzas',
      asistente_bucodental: 'Asistente Bucodental',
      sin_curso: 'Sin curso',
      identified: 'DAM',
      anonymous: 'Sin curso'
    };
    return labels[type] || type || 'Sin curso';
  }

  getCursoValues(lead: Lead | null | undefined): string[] {
    if (!lead) return ['sin_curso'];

    const valid = ['dam', 'administracion_finanzas', 'asistente_bucodental'];

    // Si course_interests es un array (aunque esté vacío), lo usamos sin fallback a lead_type
    if (Array.isArray(lead.course_interests)) {
      const values = lead.course_interests.filter(value => valid.includes(value));
      return values.length > 0 ? Array.from(new Set(values)) : ['sin_curso'];
    }

    // Solo caer al lead_type si course_interests no está definido (dato antiguo)
    if (lead.lead_type && valid.includes(lead.lead_type)) return [lead.lead_type];

    return ['sin_curso'];
  }

  getCursoLabels(lead: Lead | null | undefined): string[] {
    return this.getCursoValues(lead).map(type => this.getCursoLabel(type));
  }

  getCursoBadge(type: string | undefined): string {
    if (!type) return 'curso-none';
    const classes: Record<string, string> = {
      dam: 'curso-dam',
      administracion_finanzas: 'curso-admin',
      asistente_bucodental: 'curso-bucodental',
      sin_curso: 'curso-none',
      identified: 'curso-dam',
      anonymous: 'curso-none'
    };
    return classes[type] || 'curso-none';
  }

  getComercialNombre(assignedTo: string | null | undefined): string {
    if (!assignedTo) return 'Sin asignar';
    const user = this.users.find(u => u.id === assignedTo);
    return user?.display_name || 'Sin asignar';
  }

  getComercialInitials(assignedTo: string | null | undefined): string {
    const nombre = this.getComercialNombre(assignedTo);
    if (nombre === 'Sin asignar') return 'SA';
    return nombre.split(' ').map((part: string) => part[0]).join('').toUpperCase().slice(0, 2);
  }

  getActividadLabel(status: string | undefined): string {
    if (!status) return 'Sin actividad';
    const labels: Record<string, string> = {
      new: 'Nuevo cliente',
      in_progress: 'Seguimiento realizado',
      hot: 'Seguimiento pendiente',
      lost: 'Sin actividad',
      converted: 'Venta realizada',
      finalized: 'Venta finalizada'
    };
    return labels[status] || 'Sin actividad';
  }

  getExactDateTime(dateStr: string | undefined): string {
    if (!dateStr) return 'Sin fecha';
    const date = new Date(dateStr);
    if (Number.isNaN(date.getTime())) return 'Sin fecha';
    return date.toLocaleString('es-ES', {
      day: '2-digit',
      month: '2-digit',
      year: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  }

  getSeguimientoLabel(lead: Lead): string {
    const overdue = Number(lead.overdue_followups_count || 0);
    const pending = Number(lead.pending_followups_count || 0);
    if (overdue > 0) return `${overdue} vencida${overdue === 1 ? '' : 's'}`;
    if (pending > 0) return `${pending} pendiente${pending === 1 ? '' : 's'}`;
    return 'Sin pendientes';
  }

  getSeguimientoClass(lead: Lead): string {
    if (Number(lead.overdue_followups_count || 0) > 0) return 'follow-overdue';
    if (Number(lead.pending_followups_count || 0) > 0) return 'follow-pending';
    return 'follow-empty';
  }

  getNextFollowUpLabel(lead: Lead): string {
    if (!lead.next_follow_up_at) return 'Sin proxima accion';
    return this.getExactDateTime(lead.next_follow_up_at);
  }
}
