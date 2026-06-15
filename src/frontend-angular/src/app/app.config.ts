// ============================================================
// APP CONFIG - SALESINTELLIGENCEPLATFORM ANGULAR
// FASTAPI CONNECTION READY
// ============================================================

import {
  ApplicationConfig,
  provideBrowserGlobalErrorListeners,
  provideZoneChangeDetection,
} from '@angular/core';

import {
  provideRouter,
} from '@angular/router';

import {
  provideHttpClient,
} from '@angular/common/http';

import {
  routes,
} from './app.routes';


// ============================================================
// APP CONFIG
// ============================================================

export const appConfig: ApplicationConfig = {
  providers: [
    // ========================================================
    // ANGULAR CORE
    // ========================================================

    provideBrowserGlobalErrorListeners(),

    provideZoneChangeDetection({
      eventCoalescing: true,
    }),

    // ========================================================
    // ROUTING
    // ========================================================

    provideRouter(
      routes
    ),

    // ========================================================
    // HTTP CLIENT
    // ========================================================
    // Necesario para conectar Angular con FastAPI:
    //
    // http://127.0.0.1:8000
    //
    // Endpoints principales:
    // - POST /api/chat
    // - POST /api/auth/login
    // - GET  /api/dashboard/summary
    // - GET  /api/leads
    // - GET  /api/leads/{id}

    // Sin withFetch(): el HttpClient usa XHR, que zone.js intercepta de forma
    // fiable para disparar la deteccion de cambios al recibir cada respuesta.
    // Con fetch, muchas respuestas no refrescaban la vista (listas "Cargando...",
    // historial vacio, etc.) hasta una segunda interaccion.
    provideHttpClient(),
  ],
};
