import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { FormsModule } from '@angular/forms';
import { HttpClient } from '@angular/common/http';
import { Router } from '@angular/router';
import { AuthService } from '../../core/services/auth.service';
import { AppLanguage, PreferencesService } from '../../core/services/preferences.service';

// Servicio simple de i18n en memoria
const TRANSLATIONS: Record<string, Record<string, string>> = {
  es: {
    idioma: 'Idioma',
    idioma_desc: 'Cambia el idioma de la aplicación.',
    roles: 'Roles y permisos',
    roles_desc: 'Gestiona los roles de usuario y sus permisos.',
    añadir_rol: 'Añadir nuevo rol',
    rol: 'Rol',
    descripcion: 'Descripción',
    usuarios: 'Usuarios',
    seguridad: 'Seguridad',
    seguridad_desc: 'Gestiona opciones relacionadas con la seguridad de tu cuenta.',
    cambiar_pass: 'Cambiar contraseña',
    cambiar_pass_desc: 'Actualiza tu contraseña regularmente para mantener tu cuenta segura.',
    eliminar_cuenta: 'Eliminar cuenta',
    eliminar_cuenta_desc: 'Esta acción es permanente y no se puede deshacer.',
    admin_desc: 'Acceso completo a todas las funcionalidades.',
    comercial_desc: 'Gestiona ventas, clientes y actividades.',
    readonly_desc: 'Solo puede visualizar la información.',
  },
  en: {
    idioma: 'Language',
    idioma_desc: 'Change the application language.',
    roles: 'Roles & permissions',
    roles_desc: 'Manage user roles and their permissions.',
    añadir_rol: 'Add new role',
    rol: 'Role',
    descripcion: 'Description',
    usuarios: 'Users',
    seguridad: 'Security',
    seguridad_desc: 'Manage security-related options for your account.',
    cambiar_pass: 'Change password',
    cambiar_pass_desc: 'Update your password regularly to keep your account secure.',
    eliminar_cuenta: 'Delete account',
    eliminar_cuenta_desc: 'This action is permanent and cannot be undone.',
    admin_desc: 'Full access to all features.',
    comercial_desc: 'Manages sales, clients and activities.',
    readonly_desc: 'Can only view information.',
  }
};

interface RoleRow {
  name: string;
  descKey: string;
  count: number;
  showMenu: boolean;
}

interface ManagedUser {
  id: string;
  name: string;
  surname?: string;
  email: string;
  role: string;
  phone?: string;
  is_active?: boolean;
}

@Component({
  selector: 'app-mi-perfil',
  standalone: true,
  imports: [CommonModule, FormsModule],
  templateUrl: './profile.component.html',
  styleUrl: './profile.component.css'
})
export class ProfileComponent implements OnInit {

  private apiUrl = 'http://localhost:8000';

  // ── PERFIL ────────────────────────────────────────────
  perfilOriginal = {
    nombres: '', apellidos: '', email: '',
    telefono: '', rol: '', zonaHoraria: '',
    dosFactor: true, notificarAsignados: true,
    notificarMensajes: true, resumenDiario: false
  };
  perfil = { ...this.perfilOriginal };

  // ── IDIOMA ────────────────────────────────────────────
  idiomaActual: AppLanguage = 'es';

  t(key: string): string {
    return TRANSLATIONS[this.idiomaActual]?.[key] ?? key;
  }

  cambiarIdioma(lang: string): void {
    this.preferences.setLanguage(lang);
  }

  // ── ROLES ─────────────────────────────────────────────
  roles: RoleRow[] = [
    { name: 'admin',    descKey: 'admin_desc',    count: 0, showMenu: false },
    { name: 'manager',  descKey: 'comercial_desc', count: 0, showMenu: false },
    { name: 'readonly', descKey: 'readonly_desc',  count: 0, showMenu: false },
  ];

  showAddRoleModal = false;
  showEditRoleModal = false;
  rolEditando: RoleRow | null = null;
  rolEditValues = { name: '', descripcion: '' };
  nuevoRol = { name: '', descripcion: '' };

  users: ManagedUser[] = [];
  usersLoading = false;
  userSaving = false;
  showAddUserModal = false;
  showEditUserModal = false;
  editingUser: ManagedUser | null = null;
  editUserValues = { name: '', surname: '', email: '', phone: '', role: 'manager' };
  newUser = {
    name: '',
    surname: '',
    email: '',
    phone: '',
    role: 'manager',
    password: '',
  };

  getRolLabel(name: string): string {
    const map: Record<string, string> = {
      admin: 'Administrador', manager: 'Comercial', readonly: 'Solo lectura'
    };
    return map[name] ?? name;
  }

  get isAdmin(): boolean {
    return this.auth.currentUser?.role === 'admin';
  }

  getManagedUserName(user: ManagedUser): string {
    return [user.name, user.surname].filter(Boolean).join(' ') || 'Sin nombre';
  }

  abrirMenuRol(rol: RoleRow, event: Event): void {
    event.stopPropagation();
    this.roles.forEach(r => r.showMenu = r === rol ? !r.showMenu : false);
  }

  cerrarMenus(): void {
    this.roles.forEach(r => r.showMenu = false);
  }

  abrirAddRole(): void {
    this.nuevoRol = { name: '', descripcion: '' };
    this.showAddRoleModal = true;
  }

  guardarNuevoRol(): void {
    if (!this.nuevoRol.name.trim()) return;
    this.roles.push({
      name: this.nuevoRol.name.trim().toLowerCase(),
      descKey: this.nuevoRol.descripcion,
      count: 0,
      showMenu: false
    });
    this.showAddRoleModal = false;
  }

  editarRol(rol: RoleRow, event: Event): void {
    event.stopPropagation();
    this.rolEditando = rol;
    this.rolEditValues = { name: rol.name, descripcion: rol.descKey };
    this.showEditRoleModal = true;
    rol.showMenu = false;
  }

  guardarRolEditado(): void {
    if (!this.rolEditando || !this.rolEditValues.name.trim()) return;
    this.rolEditando.name = this.rolEditValues.name.trim().toLowerCase();
    this.rolEditando.descKey = this.rolEditValues.descripcion;
    this.showEditRoleModal = false;
    this.rolEditando = null;
  }

  cancelEditRole(): void {
    this.showEditRoleModal = false;
    this.rolEditando = null;
  }

  eliminarRol(rol: RoleRow, event: Event): void {
    event.stopPropagation();
    rol.showMenu = false;
    if (rol.count > 0) {
      alert(`No se puede eliminar el rol "${rol.name}" porque hay ${rol.count} usuario(s) asignado(s).`);
      return;
    }
    if (!confirm(`Eliminar el rol "${rol.name}"?`)) return;
    this.roles = this.roles.filter(r => r !== rol);
  }

  loadUsers(): void {
    if (!this.isAdmin) return;
    this.usersLoading = true;
    this.http.get<ManagedUser[]>(`${this.apiUrl}/auth/users`).subscribe({
      next: (data) => {
        this.users = data || [];
        this.usersLoading = false;
        this.cdr.detectChanges();
      },
      error: () => {
        this.users = [];
        this.usersLoading = false;
        this.cdr.detectChanges();
      }
    });
  }

  abrirAddUser(): void {
    this.newUser = {
      name: '',
      surname: '',
      email: '',
      phone: '',
      role: 'manager',
      password: '',
    };
    this.showAddUserModal = true;
  }

  crearUsuario(): void {
    if (!this.newUser.name.trim() || !this.newUser.email.trim() || !this.newUser.password) {
      alert('Nombre, email y contrasena son obligatorios.');
      return;
    }
    if (this.newUser.password.length < 8) {
      alert('La contrasena debe tener un minimo de 8 caracteres.');
      return;
    }

    this.userSaving = true;
    this.http.post<any>(`${this.apiUrl}/auth/users`, this.newUser).subscribe({
      next: () => {
        this.userSaving = false;
        this.showAddUserModal = false;
        this.loadUsers();
        this.loadRoleCounts();
      },
      error: (err) => {
        this.userSaving = false;
        alert(err?.error?.detail || 'Error al crear el usuario.');
      }
    });
  }

  actualizarUsuarioRol(user: ManagedUser): void {
    this.http.patch<any>(`${this.apiUrl}/auth/users/${user.id}`, { role: user.role }).subscribe({
      next: () => this.loadRoleCounts(),
      error: () => alert('Error al actualizar el rol.')
    });
  }

  editarUsuario(user: ManagedUser): void {
    this.editingUser = user;
    this.editUserValues = {
      name: user.name,
      surname: user.surname || '',
      email: user.email,
      phone: user.phone || '',
      role: user.role,
    };
    this.showEditUserModal = true;
  }

  cancelEditUser(): void {
    this.showEditUserModal = false;
    this.editingUser = null;
  }

  guardarEditarUsuario(): void {
    if (!this.editingUser) return;
    if (!this.editUserValues.name.trim() || !this.editUserValues.email.trim()) {
      alert('Nombre y email son obligatorios.');
      return;
    }
    this.userSaving = true;
    this.http.patch<any>(`${this.apiUrl}/auth/users/${this.editingUser.id}`, this.editUserValues).subscribe({
      next: () => {
        this.userSaving = false;
        this.showEditUserModal = false;
        this.editingUser = null;
        this.loadUsers();
        this.loadRoleCounts();
      },
      error: (err) => {
        this.userSaving = false;
        alert(err?.error?.detail || 'Error al actualizar el usuario.');
      }
    });
  }

  toggleActivarUsuario(user: ManagedUser): void {
    const accion = user.is_active ? 'desactivar' : 'activar';
    if (!confirm(`¿Seguro que quieres ${accion} a ${user.email}?`)) return;
    this.http.patch<any>(`${this.apiUrl}/auth/users/${user.id}`, { is_active: !user.is_active }).subscribe({
      next: () => { this.loadUsers(); this.loadRoleCounts(); },
      error: () => alert(`Error al ${accion} el usuario.`)
    });
  }

  eliminarUsuario(user: ManagedUser): void {
    if (!confirm(`¿Eliminar definitivamente al usuario ${user.email}? Esta acción no se puede deshacer.`)) return;
    this.http.delete<any>(`${this.apiUrl}/auth/users/${user.id}`).subscribe({
      next: () => {
        this.users = this.users.filter(item => item.id !== user.id);
        this.loadUsers();
        this.loadRoleCounts();
      },
      error: (err) => alert(err?.error?.detail || 'Error al eliminar el usuario.')
    });
  }

  // ── CAMBIAR CONTRASEÑA ────────────────────────────────
  showPassModal = false;
  passData = { antigua: '', nueva: '', confirmar: '' };
  passError = '';
  passSaving = false;

  abrirCambiarPass(): void {
    this.passData = { antigua: '', nueva: '', confirmar: '' };
    this.passError = '';
    this.showPassModal = true;
  }

  cambiarPassword(): void {
    this.passError = '';
    if (!this.passData.antigua || !this.passData.nueva || !this.passData.confirmar) {
      this.passError = 'Rellena todos los campos.';
      return;
    }
    if (this.passData.nueva.length < 8) {
      this.passError = 'La nueva contraseña debe tener al menos 8 caracteres.';
      return;
    }
    if (this.passData.nueva !== this.passData.confirmar) {
      this.passError = 'Las contraseñas no coinciden.';
      return;
    }

    this.passSaving = true;
    const userId = this.auth.currentUser?.id;

    this.http.patch(`${this.apiUrl}/user/${userId}/password`, {
      old_password: this.passData.antigua,
      new_password: this.passData.nueva
    }).subscribe({
      next: () => {
        this.passSaving = false;
        this.showPassModal = false;
        alert(this.idiomaActual === 'es' ? 'Contraseña actualizada correctamente.' : 'Password updated successfully.');
      },
      error: (err) => {
        this.passSaving = false;
        this.passError = err?.error?.detail ?? 'Error al actualizar la contraseña.';
      }
    });
  }

  // ── ELIMINAR CUENTA ───────────────────────────────────
  showDeleteModal = false;
  deleteConfirmText = '';
  deleteError = '';
  deleting = false;

  abrirEliminarCuenta(): void {
    this.deleteConfirmText = '';
    this.deleteError = '';
    this.showDeleteModal = true;
  }

  eliminarCuenta(): void {
    if (this.deleteConfirmText !== 'ELIMINAR') {
      this.deleteError = 'Escribe ELIMINAR para confirmar.';
      return;
    }
    this.deleting = true;
    const userId = this.auth.currentUser?.id;

    this.http.delete(`${this.apiUrl}/user/${userId}`).subscribe({
      next: () => {
        this.auth.logout().subscribe(() => {
          this.router.navigate(['/login']);
        });
      },
      error: () => {
        this.deleting = false;
        this.deleteError = 'Error al eliminar la cuenta.';
      }
    });
  }

  // ── PERFIL USUARIO ────────────────────────────────────
  constructor(
    public auth: AuthService,
    private http: HttpClient,
    private router: Router,
    private preferences: PreferencesService,
    private cdr: ChangeDetectorRef
  ) {}

  ngOnInit(): void {
    this.idiomaActual = this.preferences.language;
    this.preferences.language$.subscribe(language => {
      this.idiomaActual = language;
    });
    const u = this.auth.currentUser;
    if (u) this.cargarDesdUsuario(u);
    this.auth.currentUser$.subscribe(user => {
      if (user) {
        this.cargarDesdUsuario(user);
        this.loadUsers();
      }
    });
    this.loadRoleCounts();
    this.loadUsers();
  }

  private cargarDesdUsuario(u: any): void {
    this.perfil = {
      ...this.perfil,
      nombres: u.name || '',
      apellidos: u.surname || '',
      email: u.email || '',
      telefono: u.phone || '',
      rol: u.role || '',
    };
    this.perfilOriginal = { ...this.perfil };
  }

  private loadRoleCounts(): void {
    this.http.get<any[]>(`${this.apiUrl}/users/role-counts`).subscribe({
      next: (data) => {
        data.forEach(item => {
          const rol = this.roles.find(r => r.name === item.role);
          if (rol) rol.count = item.count;
        });
      }
    });
  }

  guardarPerfil(): void {
    const userId = this.auth.currentUser?.id;
    if (!userId) return;
    const payload = {
      name: this.perfil.nombres,
      surname: this.perfil.apellidos,
      email: this.perfil.email,
      phone: this.perfil.telefono,
    };
    this.auth.updateUser(userId, payload).subscribe({
      next: () => {
        this.perfilOriginal = { ...this.perfil };
        alert('Perfil actualizado correctamente.');
      },
      error: () => alert('Error al actualizar el perfil.')
    });
  }

  deshacerCambios(): void {
    this.perfil = { ...this.perfilOriginal };
  }
}
