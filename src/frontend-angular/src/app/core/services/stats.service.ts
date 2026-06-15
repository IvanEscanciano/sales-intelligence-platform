import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';

export interface StatsOverview {
    total_leads: number;
    converted: number;
    conversion_rate: number;
    avg_cycle_days: number;
}

export interface LeadsByStatus {
    status: string;
    count: number;
    percentage: number;
}

export interface LeadsBySource {
    source: string;
    count: number;
    percentage: number;
}

export interface ActivitySummary {
    event_type: string;
    count: number;
    percentage: number;
}


@Injectable({providedIn: 'root'})
export class StatsService {
    private apiUrl = 'http://localhost:8000';

    constructor(private http: HttpClient) {}
 
  getOverview(): Observable<StatsOverview> {
    return this.http.get<StatsOverview>(`${this.apiUrl}/stats/overview`);
  }
 
  getLeadsByStatus(): Observable<LeadsByStatus[]> {
    return this.http.get<LeadsByStatus[]>(`${this.apiUrl}/stats/leads-by-status`);
  }
 
  getLeadsBySource(): Observable<LeadsBySource[]> {
    return this.http.get<LeadsBySource[]>(`${this.apiUrl}/stats/leads-by-source`);
  }
 
  getActivitiesSummary(): Observable<ActivitySummary[]> {
    return this.http.get<ActivitySummary[]>(`${this.apiUrl}/stats/activities-summary`);
  }
}