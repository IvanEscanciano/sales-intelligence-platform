import { Component, Input } from '@angular/core';

@Component({
  selector: 'app-empty-state',
  standalone: true,
  template: `
    <div class="empty-state">
      <h3>{{ title }}</h3>
      <p>{{ message }}</p>
    </div>
  `,
  styles: [`
    .empty-state { text-align: center; padding: 48px 24px; color: #888; }
    h3 { font-size: 16px; font-weight: 500; margin: 0 0 8px; color: #444; }
    p { font-size: 14px; margin: 0; }
  `]
})
export class EmptyStateComponent {
  @Input() title: string = 'Sin datos';
  @Input() message: string = 'No hay registros para mostrar.';
}
