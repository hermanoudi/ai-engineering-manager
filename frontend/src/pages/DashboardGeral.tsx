import {
  Bar,
  BarChart,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { PageHeader } from "../components/Layout";
import { SyncBadge, formatDateTime } from "../components/SyncBadge";
import { Card, ErrorState, LoadingCard, MetricCard } from "../components/ui";
import { useCollaborators, useSquadMetrics } from "../hooks/queries";

export default function DashboardGeral() {
  const metrics = useSquadMetrics();
  const collaborators = useCollaborators();

  if (metrics.isPending || collaborators.isPending) {
    return (
      <div className="space-y-6">
        <LoadingCard lines={2} />
        <LoadingCard lines={5} />
      </div>
    );
  }
  if (metrics.isError || collaborators.isError) {
    return (
      <ErrorState
        onRetry={() => {
          metrics.refetch();
          collaborators.refetch();
        }}
      />
    );
  }

  const data = metrics.data;
  const perCollaborator = collaborators.data.map((c) => ({
    name: c.name || c.email.split("@")[0],
    commits: c.gitlab.commits,
    mrs: c.gitlab.mrs_opened + c.gitlab.mrs_merged,
    approvals: c.gitlab.approvals,
  }));

  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <PageHeader
          title="Dashboard Geral"
          subtitle="Volumetria macro da squad — Kanban e GitLab unificados."
        />
        <SyncBadge lastSyncAt={data.last_sync_at} lastSyncStatus={data.last_sync_status} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 xl:grid-cols-6 gap-6">
        <MetricCard label="Total de cards" value={data.kanban.total_cards} icon="stacks" />
        <MetricCard label="Ativos" value={data.kanban.active_cards} icon="play_circle" />
        <MetricCard label="Bloqueados" value={data.kanban.blocked_cards} icon="block" />
        <MetricCard label="Na semana" value={data.kanban.done_this_week} icon="task_alt" />
        <MetricCard
          label="Tempo médio"
          value={data.kanban.avg_execution_time}
          icon="timer"
          hint="execução (dias)"
        />
        <MetricCard label="Approvals" value={data.gitlab.approvals} icon="verified" />
      </div>

      <div className="mt-6">
        <Card title="Atividade GitLab por colaborador">
          {perCollaborator.length === 0 ? (
            <p className="text-text-secondary text-sm">
              Nenhum colaborador identificado ainda — aguarde o primeiro sync do Kanban
              (última tentativa: {formatDateTime(data.last_sync_at)}).
            </p>
          ) : (
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={perCollaborator}>
                <XAxis dataKey="name" stroke="#b3b3b3" fontSize={12} />
                <YAxis stroke="#b3b3b3" fontSize={12} allowDecimals={false} />
                <Tooltip
                  cursor={{ fill: "#282828" }}
                  contentStyle={{ background: "#282828", border: "none", borderRadius: 8 }}
                />
                <Legend />
                <Bar dataKey="commits" name="Commits" fill="#1db954" radius={[4, 4, 0, 0]} />
                <Bar dataKey="mrs" name="MRs" fill="#53e076" radius={[4, 4, 0, 0]} />
                <Bar dataKey="approvals" name="Approvals" fill="#ffa42b" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          )}
        </Card>
      </div>
    </div>
  );
}
