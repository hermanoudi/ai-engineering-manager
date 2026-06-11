import { Link, useParams } from "react-router-dom";

import { PageHeader } from "../components/Layout";
import { formatDateTime } from "../components/SyncBadge";
import {
  Card,
  DataTable,
  ErrorState,
  LoadingCard,
  MetricCard,
  StatusChip,
} from "../components/ui";
import { useCollaborator } from "../hooks/queries";
import { ApiError } from "../lib/api";

export default function CollaboratorProfile() {
  const { email = "" } = useParams();
  const { data, isPending, isError, error, refetch } = useCollaborator(email);

  if (isPending) {
    return (
      <div className="space-y-6">
        <LoadingCard lines={2} />
        <LoadingCard lines={4} />
      </div>
    );
  }
  if (isError) {
    const notFound = error instanceof ApiError && error.status === 404;
    return (
      <ErrorState
        message={notFound ? `Colaborador ${email} não encontrado.` : undefined}
        onRetry={notFound ? undefined : () => refetch()}
      />
    );
  }

  const displayName = data.name || data.email.split("@")[0];

  return (
    <div>
      <Link
        to="/membros"
        className="mb-4 inline-flex items-center gap-1 text-sm text-text-secondary hover:text-white"
      >
        <span className="material-symbols-outlined text-base">arrow_back</span>
        Membros da Squad
      </Link>

      <div className="flex items-center gap-4 mb-8">
        <span className="flex h-16 w-16 items-center justify-center rounded-full bg-primary/20 text-2xl font-extrabold text-primary">
          {displayName[0].toUpperCase()}
        </span>
        <div>
          <PageHeader title={displayName} />
          <p className="-mt-7 font-mono text-sm text-text-secondary">{data.email}</p>
        </div>
      </div>

      <h2 className="tech-label mb-3">Fluxo no Kanban</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
        <MetricCard label="Cards ativos" value={data.kanban.active_cards} icon="view_kanban" />
        <MetricCard label="Bloqueados" value={data.kanban.blocked_cards} icon="block" />
        <MetricCard
          label="Concluídos na semana"
          value={data.kanban.done_this_week}
          icon="task_alt"
        />
        <MetricCard
          label="Tempo médio"
          value={data.kanban.avg_execution_time}
          icon="timer"
          hint="execução (dias)"
        />
      </div>

      <h2 className="tech-label mt-8 mb-3">Atividade no GitLab</h2>
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
        <MetricCard label="Commits" value={data.gitlab.commits} icon="commit" />
        <MetricCard label="MRs abertos" value={data.gitlab.mrs_opened} icon="merge" />
        <MetricCard label="MRs merged" value={data.gitlab.mrs_merged} icon="done_all" />
        <MetricCard label="Approvals" value={data.gitlab.approvals} icon="verified" />
      </div>

      <div className="mt-8">
        <Card title="Cards no Kanban">
          {!data.cards || data.cards.length === 0 ? (
            <p className="text-sm text-text-secondary">Nenhum card associado.</p>
          ) : (
            <DataTable headers={["Card", "Tipo", "Criado em", "Concluído em", "Execução", "Status"]}>
              {data.cards.map((card) => (
                <tr key={card.cod_card} className="hover:bg-surface-elevated transition-colors">
                  <td className="py-3 pr-4 font-mono text-xs">{card.cod_card}</td>
                  <td className="py-3 pr-4">{card.type || "—"}</td>
                  <td className="py-3 pr-4">{formatDateTime(card.created_at)}</td>
                  <td className="py-3 pr-4">{formatDateTime(card.done_date)}</td>
                  <td className="py-3 pr-4">{card.execution_time}</td>
                  <td className="py-3">
                    {card.finished ? (
                      <StatusChip tone="success">Concluído</StatusChip>
                    ) : (
                      <StatusChip tone="neutral">Em andamento</StatusChip>
                    )}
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
