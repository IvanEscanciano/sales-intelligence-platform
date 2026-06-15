import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { LeadStats } from '../models/lead.model';

@Injectable({providedIn: 'root'})
export class DashboardService {
    private apiUrl = 'http://localhost:8000';

    constructor(private http: HttpClient) {}

    getStats(): Observable<LeadStats> {
        return this.http.get<LeadStats>(`${this.apiUrl}/dashboard/stats`);
    }

    getRecentLeads(): Observable<any[]> {
        return this.http.get<any[]>(`${this.apiUrl}/dashboard/recent-leads`);
    }

    getRecentConversations(): Observable<any[]> {
        return this.http.get<any[]>(`${this.apiUrl}/dashboard/recent-conversations`);
    }

    getRecentMessages(): Observable<any[]> {
        return this.http.get<any[]>(`${this.apiUrl}/dashboard/recent-messages`);
    }

    getLeadStats(): Observable<any> {
        return this.http.get<any>(`${this.apiUrl}/dashboard/lead-stats`);
    }

    getActivity(): Observable<any[]> {
        return this.http.get<any[]>(`${this.apiUrl}/dashboard/activity`);
    }

    getAlerts(): Observable<any> {
        return this.http.get<any>(`${this.apiUrl}/dashboard/alerts`);
    }

    getWeeklyStats(): Observable<any> {
        return this.http.get<any>(`${this.apiUrl}/dashboard/weekly-stats`);
    }

    getUserPerformance(userId: string): Observable<any> {
        return this.http.get<any>(`${this.apiUrl}/dashboard/user-performance?user_id=${encodeURIComponent(userId)}`);
    }
}