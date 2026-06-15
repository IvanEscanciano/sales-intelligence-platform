export interface Message {
  id: number;
  sender_role: string;
  content: string;
  created_at: string;
  lead_display_name?: string;
}

export interface Conversation {
  id: number;
  lead_id: number;
  lead_display_name?: string;
  status: string;
  interest_level?: string;
  summary?: string;
  started_at: string;
  total_messages: number;
  messages?: Message[];
}
