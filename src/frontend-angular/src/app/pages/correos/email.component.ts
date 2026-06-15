import { Component, OnInit, ChangeDetectorRef, ViewChild, ElementRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { FormsModule } from '@angular/forms';
import { HttpClient, HttpParams } from '@angular/common/http';

interface EmailItem {
  id: string;
  subject: string;
  body: string;
  from_address: string;
  to_address: string;
  cc_address?: string;
  folder: string;
  status: string;
  is_starred: boolean;
  is_shared: boolean;
  read_at?: string;
  created_at: string;
  sent_by?: string;
  attachments?: { id: string; file_name: string; file_type: string; file_size: string; file_url: string }[];
  tags?: string[];
}

interface EmailStats {
  total: number;
  sent: number;
  inbox: number;
  drafts: number;
  trash: number;
  starred: number;
}

const FOLDER_LABEL: Record<string, string> = {
  inbox:  'Recibidos',
  sent:   'Enviados',
  drafts: 'Borradores',
  trash:  'Papelera',
};

@Component({
  selector: 'app-email',
  standalone: true,
  imports: [CommonModule, RouterModule, FormsModule],
  templateUrl: './email.component.html',
  styleUrl: './email.component.css'
})
export class EmailComponent implements OnInit {

  private apiUrl = 'http://localhost:8000';

  viewMode: 'list' | 'compose' = 'list';
  activeTab = 'Todos';
  activeFolder = '';
  searchQuery = '';
  isLoading = false;
  isSending = false;
  currentPage = 1;
  pageSize = 10;
  totalEmails = 0;

  @ViewChild('editorRef') editorRef!: ElementRef;

  composeData = { to: '', cc: '', subject: '', body: '' };

  emailsList: EmailItem[] = [];
  selectedEmail: EmailItem | null = null;
  stats: EmailStats = { total: 0, sent: 0, inbox: 0, drafts: 0, trash: 0, starred: 0 };

  get tabs() {
    return [
      { name: 'Todos',      count: this.stats.total,  folder: '' },
      { name: 'Enviados',   count: this.stats.sent,   folder: 'sent' },
      { name: 'Recibidos',  count: this.stats.inbox,  folder: 'inbox' },
      { name: 'Borradores', count: this.stats.drafts, folder: 'drafts' },
      { name: 'Papelera',   count: this.stats.trash,  folder: 'trash' },
    ];
  }

  constructor(private http: HttpClient, private cdRef: ChangeDetectorRef) {}

  ngOnInit(): void {
    this.loadStats();
    this.loadEmails();
  }

  // ── NAVEGACIÓN ────────────────────────────────────────

  changeView(mode: 'list' | 'compose'): void {
    this.viewMode = mode;
    if (mode === 'compose' && this.selectedEmail) {
      this.composeData = {
        to: this.selectedEmail.from_address,
        cc: this.selectedEmail.cc_address || '',
        subject: `Re: ${this.selectedEmail.subject}`,
        body: ''
      };
    } else if (mode === 'compose') {
      this.composeData = { to: '', cc: '', subject: '', body: '' };
    }
    setTimeout(() => {
      if (this.editorRef?.nativeElement) {
        this.editorRef.nativeElement.innerHTML = '';
      }
    }, 0);
  }

  selectTab(tab: { name: string; folder: string }): void {
    this.activeTab = tab.name;
    this.activeFolder = tab.folder;
    this.currentPage = 1;
    this.selectedEmail = null;
    this.loadEmails();
  }

  // ── CARGA DE DATOS ────────────────────────────────────

  loadStats(): void {
    this.http.get<EmailStats>(`${this.apiUrl}/emails/stats`).subscribe({
      next: (data) => { this.stats = data; this.cdRef.detectChanges(); }
    });
  }

  loadEmails(): void {
    this.isLoading = true;
    let params = new HttpParams()
      .set('page', this.currentPage)
      .set('page_size', this.pageSize);

    if (this.activeFolder) params = params.set('folder', this.activeFolder);
    if (this.searchQuery)  params = params.set('search', this.searchQuery);

    this.http.get<any>(`${this.apiUrl}/emails`, { params }).subscribe({
      next: (res) => {
        this.emailsList = [...res.items];
        this.totalEmails = res.total;
        if (this.emailsList.length > 0 && !this.selectedEmail) {
          this.loadEmailDetail(this.emailsList[0].id);
        }
        this.isLoading = false;
        this.cdRef.detectChanges();
      },
      error: () => { this.isLoading = false; }
    });
  }

  loadEmailDetail(id: string): void {
    this.http.get<EmailItem>(`${this.apiUrl}/emails/${id}`).subscribe({
      next: (data) => { this.selectedEmail = data; this.cdRef.detectChanges(); }
    });
  }

  selectEmail(email: EmailItem): void {
    this.loadEmailDetail(email.id);
    this.viewMode = 'list';
  }

  onSearch(): void {
    this.currentPage = 1;
    this.selectedEmail = null;
    this.loadEmails();
  }

  // ── EDITOR RICH TEXT ──────────────────────────────────

  onEditorInput(): void {
    if (this.editorRef?.nativeElement) {
      this.composeData.body = this.editorRef.nativeElement.innerHTML;
    }
  }

  formatText(command: string): void {
    document.execCommand(command, false);
    this.editorRef?.nativeElement?.focus();
    this.onEditorInput();
  }

  formatBlock(event: Event): void {
    const tag = (event.target as HTMLSelectElement).value;
    document.execCommand('formatBlock', false, tag);
    this.editorRef?.nativeElement?.focus();
    this.onEditorInput();
  }

  // ── ENVÍO ─────────────────────────────────────────────

  sendEmail(): void {
    const bodyHtml = this.editorRef?.nativeElement?.innerHTML?.trim() || '';

    if (!this.composeData.to || !this.composeData.subject) {
      alert('Rellena al menos Para y Asunto.');
      return;
    }
    if (!bodyHtml || bodyHtml === '<br>') {
      alert('El cuerpo del correo no puede estar vacío.');
      return;
    }

    this.isSending = true;

    const payload = {
      from_address: 'info@salesintelligenceplatform.es',
      to_address: this.composeData.to,
      cc_address: this.composeData.cc || null,
      subject: this.composeData.subject,
      body: bodyHtml,
      folder: 'sent',
      status: 'sent',
    };

    this.http.post<any>(`${this.apiUrl}/emails`, payload).subscribe({
      next: () => {
        this.isSending = false;
        this.changeView('list');
        this.loadEmails();
        this.loadStats();
      },
      error: () => {
        this.isSending = false;
        alert('Error al enviar el correo.');
      }
    });
  }

  // ── HELPERS ───────────────────────────────────────────

  getFolderLabel(folder: string): string {
    return FOLDER_LABEL[folder] ?? folder;
  }

  formatFecha(fecha?: string | null): string {
    if (!fecha) return '—';
    return new Date(fecha).toLocaleString('es-ES', { dateStyle: 'short', timeStyle: 'short' });
  }

  getStatusLabel(status: string): string {
    const map: Record<string, string> = {
      sent:     'Enviado',
      received: 'Recibido',
      draft:    'Borrador',
      trash:    'Papelera',
    };
    return map[status] ?? status;
  }
}