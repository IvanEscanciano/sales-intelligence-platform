import { Component, Input } from '@angular/core';
import { CommonModule } from '@angular/common';

@Component({
  selector: 'app-badge',
  standalone: true,
  imports: [CommonModule],
  template: `<span class="badge badge-{{status}}">{{ label }}</span>`,
  styles: [`
    .badge { padding: 3px 10px; border-radius: 20px; font-size: 12px; font-weight: 500; }
    .badge-new { background: #e8f4fd; color: #185FA5; }
    .badge-active { background: #e1f5ee; color: #0F6E56; }
    .badge-hot { background: #faece7; color: #993C1D; }
    .badge-closed { background: #f1efe8; color: #5F5E5A; }
    .badge-interest { background: #faeeda; color: #854F0B; }
  `]
})
export class BadgeComponent {
  @Input() status: string = 'new';
  @Input() label: string = '';
}
