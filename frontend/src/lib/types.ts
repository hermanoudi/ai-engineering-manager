export interface KanbanAggregates {
  active_cards: number;
  blocked_cards: number;
  done_this_week: number;
  avg_execution_time: number;
  total_cards: number;
}

export interface GitlabCounters {
  commits: number;
  mrs_opened: number;
  mrs_merged: number;
  approvals: number;
}

export interface Collaborator {
  email: string;
  name: string;
  squad: string;
  kanban: KanbanAggregates;
  gitlab: GitlabCounters;
  updated_at?: string | null;
  cards?: CardSummary[];
}

export interface CardSummary {
  cod_card: string;
  type: string;
  owner: string;
  email: string;
  created_at: string | null;
  done_date: string | null;
  deadline?: string | null;
  finished?: boolean;
  execution_time: number;
}

export interface SquadMetrics {
  kanban: KanbanAggregates;
  gitlab: GitlabCounters;
  last_sync_at: string | null;
  last_sync_status: string | null;
}

export interface FlowMetrics {
  finished_cards: number;
  avg_lead_time_days: number;
  avg_cycle_time: number;
  cards: CardSummary[];
}

export interface SyncRun {
  status: "success" | "failure";
  rows_processed: number;
  error: string;
  started_at: string;
  finished_at: string | null;
}

export interface IngestionStatus {
  sync_runs: SyncRun[];
  last_webhook_event_at: string | null;
  last_sync_at: string | null;
  last_sync_status: string | null;
}

export interface LoginResponse {
  access_token: string;
  token_type: string;
  email: string;
  name: string;
}
