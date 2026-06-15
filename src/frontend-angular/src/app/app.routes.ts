import { Routes } from '@angular/router';
import { authGuard } from './core/guards/auth.guard';
import { MainLayoutComponent } from './layout/main-layout/main-layout.component';
import { LoginComponent } from './pages/login/login.component';
import { DashboardComponent } from './pages/dashboard/dashboard.component';
import { PublicComponent } from './pages/public/public.component';
import { ProfileComponent } from './pages/profile/profile.component';
import { ListVentasComponent } from './pages/ventas/list-ventas/list-ventas.component';
import { EmailComponent } from './pages/correos/email.component';
import { StatsComponent } from './pages/estadisticas/stats.component';
import { DocComponent } from './pages/documentacion/doc.component';
import { ClienteComponent } from './pages/ventas/cliente/cliente.component';
import { AlertsComponent } from './pages/alertas/alerts.component';

export const routes: Routes = [
  { path: 'chat', component: PublicComponent },
  { path: 'login', component: LoginComponent },
  {
    path: '',
    component: MainLayoutComponent,
    canActivate: [authGuard],
    children: [
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
      { path: 'dashboard', component: DashboardComponent, data: { title: 'Dashboard' } },
      { path: 'ventas', component: ListVentasComponent, data: { title: 'Ventas' } },
      { path: 'ventas/:id', component: ClienteComponent, data: { title: 'Cliente' } },
      { path: 'mail', component: EmailComponent, data: { title: 'Correos' } },
      { path: 'stats', component: StatsComponent, data: { title: 'Estadísticas' } },
      { path: 'doc', component: DocComponent, data: { title: 'Documentos' } },
      { path: 'profile', component: ProfileComponent, data: { title: 'Configuración' } },
      { path: 'alerts', component: AlertsComponent, data: { title: 'Alertas' } }

    ]
  },
  { path: '**', redirectTo: 'dashboard' }
];
