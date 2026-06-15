import { Component } from '@angular/core';
import { ChatComponent } from '../../components/chat/chat.component';

@Component({
  selector: 'app-public',
  standalone: true,
  imports: [ChatComponent],
  template: `
    <div style="min-height:100vh; background:#f5f5f5; display:flex; align-items:center; justify-content:center;">
      <h1 style="color:#1a2f5e;">Bienvenido</h1>
      <app-chat />
    </div>
  `
})
export class PublicComponent {}