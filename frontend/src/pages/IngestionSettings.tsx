import { PageHeader } from "../components/Layout";
import { formatDateTime } from "../components/SyncBadge";
import { Card, DataTable, ErrorState, LoadingCard, StatusChip } from "../components/ui";
import { useIngestionStatus } from "../hooks/queries";

export default function IngestionSettings() {
  const { data, isPending, isError, refetch } = useIngestionStatus();

  if (isPending) {
    return (
      <div className="space-y-6">
        <LoadingCard lines={2} />
        <LoadingCard lines={5} />
      </div>
    );
  }
  if (isError) return <ErrorState onRetry={() => refetch()} />;

  const lastRun = data.sync_runs[0];

  return (
    <div>
      <PageHeader
        title="Configurações de Ingestão"
        subtitle="Saúde das integrações: Google Sheets (Kanban) e Webhooks do GitLab."
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <Card title="Google Sheets — Kanban">
          <div className="flex items-center justify-between">
            <div>
              <p className="tech-label">Última sincronização</p>
              <p className="mt-1 text-2xl font-bold">{formatDateTime(data.last_sync_at)}</p>
            </div>
            {lastRun?.status === "failure" ? (
              <StatusChip tone="error">Falhou</StatusChip>
            ) : (
              <StatusChip tone="success">Operacional</StatusChip>
            )}
          </div>
          {lastRun?.status === "failure" && (
            <p className="mt-3 flex items-center gap-2 text-sm text-warning">
              <span className="material-symbols-outlined text-base">warning</span>
              Última tentativa falhou — dados exibidos refletem o sync de{" "}
              {formatDateTime(data.last_sync_at)}.
            </p>
          )}
        </Card>

        <Card title="GitLab — Webhooks">
          <div className="flex items-center justify-between">
            <div>
              <p className="tech-label">Último evento recebido</p>
              <p className="mt-1 text-2xl font-bold">
                {formatDateTime(data.last_webhook_event_at)}
              </p>
            </div>
            <StatusChip tone={data.last_webhook_event_at ? "success" : "neutral"}>
              {data.last_webhook_event_at ? "Recebendo" : "Aguardando"}
            </StatusChip>
          </div>
          <p className="mt-3 font-mono text-xs text-text-secondary">
            POST /api/v1/webhooks/gitlab · autenticado via X-Gitlab-Token
          </p>
        </Card>
      </div>

      <div className="mt-6">
        <Card title="Histórico de sincronizações">
          {data.sync_runs.length === 0 ? (
            <p className="text-sm text-text-secondary">
              Nenhuma execução registrada ainda — o job roda automaticamente a cada hora.
            </p>
          ) : (
            <DataTable headers={["Início", "Fim", "Linhas processadas", "Status", "Erro"]}>
              {data.sync_runs.map((run) => (
                <tr key={run.started_at} className="hover:bg-surface-elevated transition-colors">
                  <td className="py-3 pr-4 font-mono text-xs">
                    {formatDateTime(run.started_at)}
                  </td>
                  <td className="py-3 pr-4 font-mono text-xs">
                    {formatDateTime(run.finished_at)}
                  </td>
                  <td className="py-3 pr-4">{run.rows_processed}</td>
                  <td className="py-3 pr-4">
                    {run.status === "success" ? (
                      <StatusChip tone="success">Sucesso</StatusChip>
                    ) : (
                      <StatusChip tone="error">Falha</StatusChip>
                    )}
                  </td>
                  <td className="py-3 text-xs text-text-secondary max-w-[280px] truncate">
                    {run.error || "—"}
                  </td>
                </tr>
              ))}
            </DataTable>
          )}
        </Card>
      </div>
    </div>
  );
}
