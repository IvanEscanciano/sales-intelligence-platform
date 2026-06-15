import { Component, ChangeDetectorRef } from '@angular/core';
import { RouterModule, RouterLinkActive } from '@angular/router';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { AuthService } from '../../core/services/auth.service';
import { AppLanguage, PreferencesService } from '../../core/services/preferences.service';

@Component({
  selector: 'app-sidebar',
  standalone: true,
  imports: [RouterModule, RouterLinkActive, CommonModule, FormsModule],
  templateUrl: './sidebar.component.html',
  styleUrl: './sidebar.component.css'
})
export class SidebarComponent {

  private apiUrl = 'http://localhost:8000';
  idiomaActual: AppLanguage = 'es';

  // ── MODAL PERFIL ──────────────────────────────────────
  showPerfilModal = false;
  perfilData = { name: '', surname: '', email: '', phone: '', avatar_url: '' };
  perfilOriginal = { ...this.perfilData };
  perfilSaving = false;

  // Cambiar contraseña dentro del modal
  showPassSection = false;
  passData = { antigua: '', nueva: '', confirmar: '' };
  passError = '';
  passSaving = false;

  // ── MODAL AYUDA ───────────────────────────────────────
  showAyudaModal = false;

  constructor(
    public auth: AuthService,
    private http: HttpClient,
    private cdRef: ChangeDetectorRef,
    private preferences: PreferencesService
  ) {
    this.idiomaActual = this.preferences.language;
    this.preferences.language$.subscribe(language => {
      this.idiomaActual = language;
      this.cdRef.markForCheck();
    });
  }

  getUserInitials(): string {
    const name = this.auth.currentUser?.name || '';
    const surname = this.auth.currentUser?.surname || '';
    return ((name[0] || '') + (surname[0] || '')).toUpperCase() || 'U';
  }

  getUserNombre(): string {
    const u = this.auth.currentUser;
    if (!u) return 'Usuario';
    return [u.name, u.surname].filter(Boolean).join(' ');
  }

  getUserRol(): string {
    const map: Record<string, string> = {
      admin: 'Administrador', manager: 'Comercial', readonly: 'Solo lectura'
    };
    return map[this.auth.currentUser?.role || ''] ?? this.auth.currentUser?.role ?? 'Comercial';
  }

  getAvatarUrl(): string {
  const url = (this.auth.currentUser as any)?.avatar_url || this.perfilData.avatar_url;
  if (!url) return '';
  return url.startsWith('http') ? url : `http://localhost:8000${url}`;
}

  // ── PERFIL ────────────────────────────────────────────

  abrirPerfil(): void {
    const u = this.auth.currentUser;
    this.perfilData = {
      name: u?.name || '',
      surname: u?.surname || '',
      email: u?.email || '',
      phone: u?.phone || '',
      avatar_url: (u as any)?.avatar_url || '',
    };
    this.perfilOriginal = { ...this.perfilData };
    this.showPassSection = false;
    this.passData = { antigua: '', nueva: '', confirmar: '' };
    this.passError = '';
    this.showPerfilModal = true;
  }

  guardarPerfil(): void {
  const userId = this.auth.currentUser?.id;
  if (!userId) return;
  this.perfilSaving = true;

  // avatar_url se actualiza por separado via onAvatarSelected, no aquí
  const { avatar_url, ...payload } = this.perfilData;

  this.auth.updateUser(userId, payload).subscribe({
    next: () => {
      this.perfilSaving = false;
      this.showPerfilModal = false;
      this.cdRef.detectChanges();
    },
    error: () => {
      this.perfilSaving = false;
      this.cdRef.detectChanges();
      alert('Error al guardar el perfil.');
    }
  });
}

  // ── AVATAR ────────────────────────────────────────────

  onAvatarSelected(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    if (!file) return;

    const userId = this.auth.currentUser?.id;
    if (!userId) return;

    const formData = new FormData();
    formData.append('file', file);

    this.http.post<{ avatar_url: string }>(
      `${this.apiUrl}/user/${userId}/avatar`, formData
    ).subscribe({
      next: (res) => {
        this.perfilData.avatar_url = res.avatar_url;
        const merged = { ...this.auth.currentUser, avatar_url: res.avatar_url };
        localStorage.setItem('currentUser', JSON.stringify(merged));
        this.cdRef.detectChanges();
      },
      error: (err) => alert(err?.error?.detail ?? 'Error al subir la imagen.')
    });
  }

  // ── CONTRASEÑA ────────────────────────────────────────

  cambiarPassword(): void {
    this.passError = '';
    if (!this.passData.antigua || !this.passData.nueva || !this.passData.confirmar) {
      this.passError = 'Rellena todos los campos.'; return;
    }
    if (this.passData.nueva.length < 8) {
      this.passError = 'Mínimo 8 caracteres.'; return;
    }
    if (this.passData.nueva !== this.passData.confirmar) {
      this.passError = 'Las contraseñas no coinciden.'; return;
    }
    this.passSaving = true;
    const userId = this.auth.currentUser?.id;
    this.http.patch(`${this.apiUrl}/user/${userId}/password`, {
      old_password: this.passData.antigua,
      new_password: this.passData.nueva
    }).subscribe({
      next: () => {
        this.passSaving = false;
        this.showPassSection = false;
        this.passData = { antigua: '', nueva: '', confirmar: '' };
        alert('Contraseña actualizada correctamente.');
      },
      error: (err) => {
        this.passSaving = false;
        this.passError = err?.error?.detail ?? 'Error al actualizar la contraseña.';
      }
    });
  }
}
