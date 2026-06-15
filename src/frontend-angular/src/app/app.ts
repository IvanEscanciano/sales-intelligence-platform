import { Component } from '@angular/core';
import { RouterModule } from '@angular/router';
import { PreferencesService } from './core/services/preferences.service';


@Component({
  selector: 'app-root',
  standalone: true,
  imports: [RouterModule],
  template: `
    <router-outlet />
  `
})
export class AppComponent {
  constructor(private preferences: PreferencesService) {
    this.preferences.init();
  }
}
