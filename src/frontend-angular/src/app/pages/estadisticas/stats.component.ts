import { Component, OnInit } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { StatsService } from '../../core/services/stats.service';

interface MetricCard {
  title: string;
  value: string;
  change: string;
  isPositive: boolean;
  unit?: string;
}

interface ComercialPerformance {
  name: string;
  avatar: string;
  impacts: string;
  wins: number;
  conversion: string;
  change: string;
  isPositive: boolean;
}

interface ActivityItem {
  type: string;
  count: number;
  percentage: number;
  colorClass: string;
}

// Mapa de colores para los tipos de actividad
const ACTIVITY_COLORS: Record<string, string> = {
  llamada:  'bg-blue',
  correo:   'bg-purple',
  reunion:  'bg-teal',
  tarea:    'bg-orange',
  nota:     'bg-gray',
};

// Mapa de labels legibles para los estados de lead
const STATUS_LABELS: Record<string, string> = {
  new:         'Nuevos',
  in_progress: 'En progreso',
  hot:         'Calientes',
  converted:   'Convertidos',
  finalized:   'Finalizadas',
  lost:        'Perdidos',
};

@Component({
  selector: 'app-stats',
  standalone: true,
  imports: [CommonModule, RouterModule],
  templateUrl: './stats.component.html',
  styleUrl: './stats.component.css'
})
export class StatsComponent implements OnInit {
  activeTab: string = 'Resumen';
  tabs: string[] = ['Resumen', 'Ventas', 'Actividades', 'Conversaciones', 'Correos', 'Embudo', 'Objetivos'];
  dateRange: string = '';
  isLoading = true;

  metrics: MetricCard[] = [];
  activities: ActivityItem[] = [];
  leadsByStatus: { label: string; count: number; percentage: number }[] = [];
  leadsBySource: { source: string; count: number; percentage: number }[] = [];

  // Comerciales se mantiene hardcodeado hasta que assigned_to tenga datos reales
  comerciales: ComercialPerformance[] = [
    { name: 'Rafael Álvarez', avatar: 'https://images.unsplash.com/photo-1534528741775-53994a69daeb?w=80&auto=format&fit=crop&q=60', impacts: '—', wins: 0, conversion: '—', change: '—', isPositive: true },
    { name: 'Laura Gómez',    avatar: 'https://images.unsplash.com/photo-1494790108377-be9c29b29330?w=80&auto=format&fit=crop&q=60', impacts: '—', wins: 0, conversion: '—', change: '—', isPositive: true },
    { name: 'Carlos Ruiz',    avatar: 'https://images.unsplash.com/photo-1507003211169-0a1dd7228f2d?w=80&auto=format&fit=crop&q=60', impacts: '—', wins: 0, conversion: '—', change: '—', isPositive: true },
    { name: 'Marta Sánchez',  avatar: 'https://images.unsplash.com/photo-1438761681033-6461ffad8d80?w=80&auto=format&fit=crop&q=60', impacts: '—', wins: 0, conversion: '—', change: '—', isPositive: true },
  ];

  constructor(private statsService: StatsService) {}

  ngOnInit(): void {
    this.loadStats();
  }

  private loadStats(): void {
    this.isLoading = true;

    // Overview — métricas superiores
    this.statsService.getOverview().subscribe({
      next: (data) => {
        this.metrics = [
          {
            title: 'Leads totales',
            value: data.total_leads?.toLocaleString('es-ES') ?? '—',
            change: '—',
            isPositive: true
          },
          {
            title: 'Leads ganados',
            value: data.converted?.toLocaleString('es-ES') ?? '—',
            change: '—',
            isPositive: true
          },
          {
            title: 'Tasa de conversión',
            value: data.conversion_rate != null ? `${data.conversion_rate}%` : '—',
            change: '—',
            isPositive: true
          },
          {
            title: 'Ciclo medio de venta',
            value: data.avg_cycle_days != null ? `${data.avg_cycle_days} días` : '—',
            change: '—',
            isPositive: true
          },
        ];
        this.isLoading = false;
      },
      error: () => { this.isLoading = false; }
    });

    // Leads por estado
    this.statsService.getLeadsByStatus().subscribe({
      next: (data) => {
        this.leadsByStatus = data.map(item => ({
          label: STATUS_LABELS[item.status] ?? item.status,
          count: item.count,
          percentage: item.percentage
        }));
      }
    });

    // Leads por origen
    this.statsService.getLeadsBySource().subscribe({
      next: (data) => { this.leadsBySource = data; }
    });

    // Actividades desde lead_interaction
    this.statsService.getActivitiesSummary().subscribe({
      next: (data) => {
        this.activities = data.map(item => ({
          type: item.event_type.charAt(0).toUpperCase() + item.event_type.slice(1),
          count: item.count,
          percentage: item.percentage,
          colorClass: ACTIVITY_COLORS[item.event_type.toLowerCase()] ?? 'bg-gray'
        }));
      }
    });
  }

  exportCSV(): void {
    const sections: string[][] = [
      ['Seccion', 'Nombre', 'Valor', 'Detalle'],
      ...this.metrics.map(metric => ['Metricas', metric.title, metric.value, metric.change]),
      ...this.leadsByStatus.map(item => ['Leads por estado', item.label, String(item.count), `${item.percentage}%`]),
      ...this.leadsBySource.map(item => ['Leads por origen', item.source, String(item.count), `${item.percentage}%`]),
      ...this.activities.map(item => ['Actividades', item.type, String(item.count), `${item.percentage}%`]),
      ...this.comerciales.map(item => ['Comerciales', item.name, String(item.wins), item.conversion]),
    ];

    const csvContent = sections
      .map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(','))
      .join('\n');
    const blob = new Blob(['\uFEFF' + csvContent], { type: 'text/csv;charset=utf-8;' });
    const url = URL.createObjectURL(blob);
    const link = document.createElement('a');
    link.href = url;
    link.download = `estadisticas_${new Date().toISOString().slice(0, 10)}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  }
}
