import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpParams } from '@angular/common/http';
import { AuthService } from '../../core/services/auth.service';

interface SummaryCard {
  title: string;
  value: string;
  subtext: string;
  iconType: 'folder' | 'document' | 'storage' | 'shared';
  bgClass: string;
}

interface FolderItem {
  id: string;
  name: string;
  count: number;
  is_shared: boolean;
}

interface DocumentItem {
  id: string;
  name: string;
  folder_name: string;
  mime_type: string;
  file_size: number;
  uploaded_by: string;
  created_at: string;
  is_shared: boolean;
}

const MIME_ICON: Record<string, string> = {
  'application/pdf': 'icon-pdf',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'icon-excel',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'icon-word',
  'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'icon-ppt',
  'application/zip': 'icon-zip',
};

const MIME_LABEL: Record<string, string> = {
  'application/pdf': 'PDF',
  'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet': 'Excel',
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': 'Word',
  'application/vnd.openxmlformats-officedocument.presentationml.presentation': 'PowerPoint',
  'application/zip': 'ZIP',
};

@Component({
  selector: 'app-documentos',
  standalone: true,
  imports: [CommonModule, RouterModule, FormsModule],
  templateUrl: './doc.component.html',
  styleUrl: './doc.component.css'
})
export class DocComponent implements OnInit {

  private apiUrl = 'http://localhost:8000';

  // Estado
  isLoading = false;
  searchQuery = '';
  filterTipo = '';
  filterCompartido = '';
  selectedFolderId = '';
  selectedFolderName = '';
  currentPage = 1;
  pageSize = 10;
  totalDocs = 0;
  viewMode: 'list' | 'grid' = 'list';
  sortField = 'date';
  sortAsc = false;

  // Modales
  showNewFolderModal = false;
  showUploadModal = false;
  newFolderName = '';
  selectedFile: File | null = null;
  uploadFolderId = '';

  // Datos
  summaryCards: SummaryCard[] = [];
  folders: FolderItem[] = [];
  documents: DocumentItem[] = [];

  constructor(private http: HttpClient, private cdRef: ChangeDetectorRef, private auth: AuthService) { }

  ngOnInit(): void {
    this.loadStats();
    this.loadFolders();
    this.loadDocuments();
  }

  // ── CARGA DE DATOS ──────────────────────────────────────

  loadStats(): void {
    this.http.get<any>(`${this.apiUrl}/documents/stats`).subscribe({
      next: (data) => {
        const storageUsed = this.formatSize(data.storage_bytes || 0);
        this.summaryCards = [
          { title: 'Carpetas', value: String(data.total_folders), subtext: 'carpetas activas', iconType: 'folder', bgClass: 'bg-icon-purple' },
          { title: 'Documentos', value: String(data.total_docs), subtext: 'documentos activos', iconType: 'document', bgClass: 'bg-icon-green' },
          { title: 'Almacenamiento', value: storageUsed, subtext: 'almacenados', iconType: 'storage', bgClass: 'bg-icon-orange' },
          { title: 'Documentos compartidos', value: String(data.shared_count), subtext: 'compartidos', iconType: 'shared', bgClass: 'bg-icon-blue' },
        ];
        this.cdRef.detectChanges();
      }
    });
  }

  loadFolders(): void {
    this.http.get<FolderItem[]>(`${this.apiUrl}/documents/folders`).subscribe({
      next: (data) => {
        this.folders = [...data];
        this.cdRef.detectChanges();
      }
    });
  }

  loadDocuments(): void {
    this.isLoading = true;
    let params = new HttpParams()
      .set('page', this.currentPage)
      .set('page_size', this.pageSize);

    if (this.selectedFolderId) params = params.set('folder_id', this.selectedFolderId);
    if (this.filterTipo) params = params.set('mime_type', this.filterTipo);
    if (this.filterCompartido) params = params.set('is_shared', this.filterCompartido === 'si' ? 'true' : 'false');
    if (this.searchQuery) params = params.set('search', this.searchQuery);

    this.http.get<any>(`${this.apiUrl}/documents`, { params }).subscribe({
      next: (res) => {
        this.documents = [...res.items];
        this.totalDocs = res.total;
        this.isLoading = false;
        this.cdRef.detectChanges();
      },
      error: () => { this.isLoading = false; }
    });
  }

  // ── HELPERS ─────────────────────────────────────────────

  get totalPages(): number {
    return Math.ceil(this.totalDocs / this.pageSize);
  }

  getPageNumbers(): number[] {
    const total = this.totalPages;
    if (total <= 5) return Array.from({ length: total }, (_, i) => i + 1);
    const pages: number[] = [1];
    if (this.currentPage > 3) pages.push(-1);
    for (let i = Math.max(2, this.currentPage - 1); i <= Math.min(total - 1, this.currentPage + 1); i++) pages.push(i);
    if (this.currentPage < total - 2) pages.push(-1);
    pages.push(total);
    return pages;
  }

  goToPage(page: number): void {
    if (page >= 1 && page <= this.totalPages) {
      this.currentPage = page;
      this.loadDocuments();
    }
  }

  selectFolder(id: string, name: string): void {
    if (this.selectedFolderId === id) {
      this.selectedFolderId = '';
      this.selectedFolderName = '';
    } else {
      this.selectedFolderId = id;
      this.selectedFolderName = name;
    }
    this.currentPage = 1;
    this.loadDocuments();
  }

  onSearch(): void { this.currentPage = 1; this.loadDocuments(); }
  onFilter(): void { this.currentPage = 1; this.loadDocuments(); }
  onPageSizeChange(): void { this.currentPage = 1; this.loadDocuments(); }

  sortBy(field: string): void {
    if (this.sortField === field) this.sortAsc = !this.sortAsc;
    else { this.sortField = field; this.sortAsc = true; }
  }

  getIconClass(mimeType: string): string {
    return MIME_ICON[mimeType] ?? 'icon-zip';
  }

  getTypeLabel(mimeType: string): string {
    return MIME_LABEL[mimeType] ?? 'FILE';
  }

  formatSize(bytes: number): string {
    if (!bytes) return '0 KB';
    if (bytes >= 1073741824) return (bytes / 1073741824).toFixed(1) + ' GB';
    if (bytes >= 1048576) return (bytes / 1048576).toFixed(1) + ' MB';
    return Math.round(bytes / 1024) + ' KB';
  }

  formatFecha(fecha: string): string {
    if (!fecha) return '—';
    return new Date(fecha).toLocaleString('es-ES', { dateStyle: 'short', timeStyle: 'short' });
  }

  min(a: number, b: number): number { return Math.min(a, b); }

  // ── CARPETAS ─────────────────────────────────────────────

  openNewFolder(): void { this.showNewFolderModal = true; this.newFolderName = ''; }
  closeNewFolder(): void { this.showNewFolderModal = false; }

  createFolder(): void {
    console.log('createFolder llamado', this.newFolderName);
    if (!this.newFolderName.trim()) return;
    this.http.post<any>(`${this.apiUrl}/documents/folders`, { name: this.newFolderName.trim() }).subscribe({
      next: (res) => {
        console.log('carpeta creada', res);  // ← añade
        this.showNewFolderModal = false;
        this.loadFolders();
        this.loadStats();
      },
      error: (err) => {
        console.error('error al crear carpeta', err);  // ← añade
        alert('Error al crear la carpeta.')
      }
    });
  }

  // ── DOCUMENTOS ───────────────────────────────────────────

  openUpload(): void { this.showUploadModal = true; this.selectedFile = null; this.uploadFolderId = this.selectedFolderId; }
  closeUpload(): void { this.showUploadModal = false; }
  onFileSelected(event: any): void { this.selectedFile = event.target.files[0] || null; }

  uploadDocument(): void {
    if (!this.selectedFile) return;
    const mimeType = this.selectedFile.type || 'application/octet-stream';
    const payload = {
      name: this.selectedFile.name,
      mime_type: mimeType,
      file_size: this.selectedFile.size,
      file_url: '',
      parent_document_id: this.uploadFolderId || null,
      uploaded_by: this.auth.currentUser?.id || null,
    };
    this.http.post<any>(`${this.apiUrl}/documents`, payload).subscribe({
      next: () => {
        this.showUploadModal = false;
        this.loadDocuments();
        this.loadStats();
      },
      error: () => alert('Error al subir el documento.')
    });
  }

  deleteDocument(id: string, name: string): void {
    if (!confirm(`¿Eliminar "${name}"?`)) return;
    this.http.delete<any>(`${this.apiUrl}/documents/${id}`).subscribe({
      next: () => { this.loadDocuments(); this.loadStats(); },
      error: () => alert('Error al eliminar el documento.')
    });
  }

  shareDocument(doc: DocumentItem): void {
    navigator.clipboard?.writeText(doc.name).then(() => alert(`Enlace de "${doc.name}" copiado al portapapeles`));
  }
}
