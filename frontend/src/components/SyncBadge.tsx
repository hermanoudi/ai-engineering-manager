import { StatusChip } from "./ui";

export function formatDateTime(iso: string | null | undefined): string {
  if (!iso) return "nunca";
  return new Date(iso).toLocaleString("pt-BR", {
    day: "2-digit",
    month: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
  });
}

export function SyncBadge({
  lastSyncAt,
  lastSyncStatus,
}: {
  lastSyncAt: string | null;
  lastSyncStatus: string | null;
}) {
  const failed = lastSyncStatus === "failure";
  return (
    <div className="flex items-center gap-3">
      {failed && (
        <StatusChip tone="warning">
          <span className="material-symbols-outlined text-xs">warning</span>
          Último sync falhou — exibindo cache
        </StatusChip>
      )}
      <StatusChip tone={failed ? "neutral" : "success"}>
        <span className="material-symbols-outlined text-xs">sync</span>
        Kanban sync: {formatDateTime(lastSyncAt)}
      </StatusChip>
    </div>
  );
}
