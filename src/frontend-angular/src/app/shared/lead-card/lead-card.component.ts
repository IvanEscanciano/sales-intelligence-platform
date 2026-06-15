import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';
import { RouterModule } from '@angular/router';
import { BadgeComponent } from '../badge/badge.component';
import { Lead } from '../../core/models/lead.model';

@Component({
  selector: 'app-lead-card',
  standalone: true,
  imports: [CommonModule, RouterModule, BadgeComponent],
  template: `
    <a class="lead-card" [routerLink]="['/leads', lead.id]">
      <div>
        <h3>{{ lead.display_name || 'Lead sin nombre' }}</h3>
        <p>{{ lead.email || 'Sin email' }}</p>
      </div>
      <div class="lead-meta">
        <app-badge [status]="lead.status" [label]="lead.status"></app-badge>
        <small>{{ lead.updated_at | date:'dd/MM/yyyy HH:mm' }}</small>
      </div>
    </a>
  `,
  styles: [`
    .lead-card { display: flex; justify-content: space-between; align-items: center; padding: 14px 16px; border-bottom: 0.5px solid #e0e0e0; text-decoration: none; color: inherit; transition: background 0.15s; }
    .lead-card:hover { background: #f8f8f8; }
    h3 { font-size: 14px; font-weight: 500; margin: 0 0 2px; }
    p { font-size: 13px; color: #888; margin: 0; }
    .lead-meta { display: flex; flex-direction: column; align-items: flex-end; gap: 4px; }
    small { font-size: 11px; color: #aaa; }
  `]
})
export class LeadCardComponent {
  @Input() lead!: Lead;
}
