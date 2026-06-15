import { Component, OnInit, ChangeDetectorRef } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { DashboardService } from '../../core/services/dashboard.service';
import { AuthService } from '../../core/services/auth.service';
import { forkJoin, of } from 'rxjs';

@Component({
  selector: 'app-dashboard',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './dashboard.component.html',
  styleUrl: './dashboard.component.css'
})
export class DashboardComponent implements OnInit {
  leadStats: any = null;
  yesterday: any = null;
  activity: any[] = [];
  alerts: any = null;
  weeklyStats: any = null;
  myPerformance: any = null;
  loading = true;

  constructor(
    private dashboardService: DashboardService,
    private cdr: ChangeDetectorRef,
    public auth: AuthService
  ) {}

  ngOnInit() {
    const userId = this.auth.currentUser?.id;
    forkJoin({
      leadStats: this.dashboardService.getLeadStats(),
      activity: this.dashboardService.getActivity(),
      alerts: this.dashboardService.getAlerts(),
      weeklyStats: this.dashboardService.getWeeklyStats(),
      myPerformance: userId
        ? this.dashboardService.getUserPerformance(userId)
        : of(null)
    }).subscribe({
      next: (res) => {
        this.leadStats = res.leadStats?.stats;
        this.yesterday = res.leadStats?.yesterday;
        this.activity = res.activity;
        this.alerts = res.alerts;
        this.weeklyStats = res.weeklyStats;
        this.myPerformance = res.myPerformance;
        this.loading = false;
        this.cdr.detectChanges();
      },
      error: (err) => {
        console.error('Error:', err);
        this.loading = false;
        this.cdr.detectChanges();
      }
    });
  }

  getDelta(current: number, previous: number): string {
    const diff = current - previous;
    return diff >= 0 ? `+ ${diff} desde ayer` : `- ${Math.abs(diff)} desde ayer`;
  }

  getDeltaClass(current: number, previous: number): string {
    return current >= previous ? 'up' : 'down';
  }

  getGreeting(): string {
    const hour = new Date().getHours();
    if (hour < 12) return 'Buenos dias';
    if (hour < 20) return 'Buenas tardes';
    return 'Buenas noches';
  }

  getActivityLabel(item: any): string {
    const leadName = item.lead_name || 'cliente';
    if (item.sender_role === 'user') return `${leadName} envio un mensaje`;
    if (item.sender_role === 'chatbot') return `Chatbot respondio a ${leadName}`;
    if (item.status === 'converted') return 'Venta realizada';
    if (item.status === 'finalized') return 'Venta finalizada';
    if (item.status === 'new') return 'Nuevo cliente registrado';
    return `Actividad de ${leadName}`;
  }

  getActivityTime(item: any): string {
    const date = new Date(item.message_at || item.updated_at);
    const now = new Date();
    const isToday = date.toDateString() === now.toDateString();
    if (isToday) {
      return date.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' });
    }

    return 'Ayer, ' + date.toLocaleTimeString('es-ES', { hour: '2-digit', minute: '2-digit' });
  }
}
