import { Component, Input, OnChanges } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-stat-card',
  standalone: true,
  imports: [CommonModule],
  template: `
    <article class="stat-card">
      <span class="stat-label">{{ label }}</span>
      <strong class="stat-value">{{ currentValue }}</strong>
    </article>
  `,
  styles: [`
    .stat-card { background: white; border: 0.5px solid #e0e0e0; border-radius: 12px; padding: 20px 24px; }
    .stat-label { font-size: 13px; color: #888; display: block; margin-bottom: 8px; }
    .stat-value { font-size: 32px; font-weight: 600; color: #1a2f5e; }
  `]
})
export class StatCardComponent implements OnChanges {
  @Input() label: string = '';
  @Input() value: number = 0;
  currentValue: number = 0;

  ngOnChanges() {
    this.currentValue = this.value;
  }
}