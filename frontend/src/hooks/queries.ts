import { useQuery } from "@tanstack/react-query";

import { api } from "../lib/api";
import type {
  Collaborator,
  FlowMetrics,
  IngestionStatus,
  SquadMetrics,
} from "../lib/types";

export function useSquadMetrics() {
  return useQuery({
    queryKey: ["squad-metrics"],
    queryFn: () => api.get<SquadMetrics>("/squad/metrics"),
  });
}

export function useCollaborators() {
  return useQuery({
    queryKey: ["collaborators"],
    queryFn: () => api.get<Collaborator[]>("/collaborators"),
  });
}

export function useCollaborator(email: string) {
  return useQuery({
    queryKey: ["collaborator", email],
    queryFn: () => api.get<Collaborator>(`/collaborators/${encodeURIComponent(email)}`),
    enabled: Boolean(email),
  });
}

export function useFlowMetrics(start?: string, end?: string) {
  const params = new URLSearchParams();
  if (start) params.set("start", start);
  if (end) params.set("end", end);
  const qs = params.toString();
  return useQuery({
    queryKey: ["flow-metrics", start ?? "", end ?? ""],
    queryFn: () => api.get<FlowMetrics>(`/flow/metrics${qs ? `?${qs}` : ""}`),
  });
}

export function useIngestionStatus() {
  return useQuery({
    queryKey: ["ingestion-status"],
    queryFn: () => api.get<IngestionStatus>("/ingestion/status"),
    refetchInterval: 30_000,
  });
}
