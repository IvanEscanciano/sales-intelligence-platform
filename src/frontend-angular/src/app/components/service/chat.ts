import { Injectable } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';

interface ChatApiResponse {
  response?: string;
  reply?: string;
  session_id?: string;
  close_chat?: boolean;
  data_state?: {
    active?: boolean;
    finished?: boolean;
    current_field?: string | null;
    imported?: boolean;
    closing_sent?: boolean;
  };
}

interface ChatReply {
  reply: string;
  session_id?: string;
  close_chat?: boolean;
  data_state?: ChatApiResponse['data_state'];
}

@Injectable({
  providedIn: 'root',
})
export class ChatService {
  private apiUrl = `http://${window.location.hostname || '127.0.0.1'}:8000/api/chat`;

  constructor(private http: HttpClient){}

  sendMessage(message: string): Observable<ChatReply>{
    const payload = { message };

    return this.http
      .post<ChatApiResponse>(this.apiUrl, payload, { withCredentials: true })
      .pipe(
        map((res) => {
          return {
            reply: res.response ?? res.reply ?? '',
            session_id: res.session_id,
            close_chat: res.close_chat ?? false,
            data_state: res.data_state,
          };
        })
      );
  }

  resetSession(): void {
    localStorage.removeItem('dq_connect_session_id');
  }
}
