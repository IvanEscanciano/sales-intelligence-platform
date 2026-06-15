import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable, BehaviorSubject, tap } from 'rxjs';
import { User } from '../models/user.model';

@Injectable({ providedIn: 'root' })
export class AuthService {
    private apiUrl = 'http://localhost:8000';
    private currentUserSubject = new BehaviorSubject<User | null>(null);
    currentUser$ = this.currentUserSubject.asObservable();

    constructor(private http: HttpClient) {
        const stored = localStorage.getItem('currentUser');
        if (stored) {
            this.currentUserSubject.next(JSON.parse(stored))
        }
    }

    //login
    login(email: string, password: string): Observable<any> {
        return this.http.post(`${this.apiUrl}/auth/login`, { email, password }, { withCredentials: true }).pipe(
            tap((res: any) => {
                if (res.user) this.currentUserSubject.next(res.user);;
                localStorage.setItem('currentUser', JSON.stringify(res.user));
            })
        );
    }

    //logout
    logout(): Observable<any> {
        return this.http.post(`${this.apiUrl}/auth/logout`, {}, { withCredentials: true }).pipe(
            tap(() => { this.currentUserSubject.next(null); localStorage.removeItem('currentUser') })
        );
    }

    get currentUser(): User | null {
        return this.currentUserSubject.value;
    }

    get isLoggedIn(): boolean {
        return !!this.currentUser;
    }

    updateUser(userId: string, fields: Partial<User>): Observable<User> {
    return this.http.patch<User>(`${this.apiUrl}/user/${userId}`, fields).pipe(
      tap((updatedUser: User) => {
        const merged = { ...this.currentUser, ...updatedUser };
        this.currentUserSubject.next(merged);
        localStorage.setItem('currentUser', JSON.stringify(merged));
      })
    );
  }

}