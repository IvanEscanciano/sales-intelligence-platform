export interface Lead {
  id?: string;
  display_name: string;
  email: string;
  phone?: string;
  city?: string;
  status: string;
  priority?: string;
  lead_type?: string;
  course_interests?: string[];
  gdpr_consent?: boolean;
  has_gdpr_consent?: boolean;
  assigned_to?: string | null;
  metadata?: any;
  created_at?: string;
  updated_at?: string;
  total_conversations?: number;
  total_messages?: number;
  last_message_at?: string;
  last_activity_at?: string;
  pending_followups_count?: number;
  overdue_followups_count?: number;
  next_follow_up_at?: string;
}

export interface LeadStats {
  total_leads: number;
  hot_leads: number;
  active_conversations: number;
  total_messages: number;
}
