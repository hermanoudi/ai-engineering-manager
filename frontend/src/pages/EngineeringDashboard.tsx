import {
  Bar,
  BarChart,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { PageHeader } from "../components/Layout";
import { SyncBadge } from "../components/SyncBadge";
import { Card, ErrorState, LoadingCard, MetricCard } from "../components/ui";
import { useSquadMetrics } from "../hooks/queries";
import { getSessionUser } from "../lib/auth";

const CHART_COLORS = ["#1db954", "#ffa42b", "#53e076", "#f15e6c"];

export default function EngineeringDashboard() {
  const { data, isPending, isError, refetch } = useSquadMetrics();
  const user = getSessionUser();

  if (isPending) {
    return (
      <div className="space-y-6">
        <LoadingCard lines={2} />
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
          {[1, 2, 3, 4].map((i) => (
            <LoadingCard key={i} />
          ))}
        </div>
      </div>
    );
  }
  if (isError) return <ErrorState onRetry={() => refetch()} />;

  const kanbanFlow = [
    { name: "Ativos", value: data.kanban.active_cards },
    { name: "Bloqueados", value: data.kanban.blocked_cards },
    { name: "Concluídos (semana)", value: data.kanban.done_this_week },
  ];
  const gitlabActivity = [
    { name: "Commits", value: data.gitlab.commits },
    { name: "MRs abertos", value: data.gitlab.mrs_opened },
    { name: "MRs merged", value: data.gitlab.mrs_merged },
    { name: "Approvals", value: data.gitlab.approvals },
  ];

  return (
    <div>
      <div className="flex flex-wrap items-start justify-between gap-4">
        <PageHeader
          title={`Bem-vindo, ${user?.name || "EM"}`}
          subtitle="Visão consolidada da engenharia em tempo real."
        />
        <SyncBadge lastSyncAt={data.last_sync_at} lastSyncStatus={data.last_sync_status} />
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-6">
        <MetricCard label="Cards ativos" value={data.kanban.active_cards} icon="view_kanban" />
        <MetricCard label="Bloqueados" value={data.kanban.blocked_cards} icon="block" />
        <MetricCard
          label="Concluídos na semana"
          value={data.kanban.done_this_week}
          icon="task_alt"
        />
        <MetricCard label="Commits" value={data.gitlab.commits} icon="commit" />
      </div>

      <div className="mt-6 grid grid-cols-1 xl:grid-cols-2 gap-6">
        <Card title="Kanban Flow">
          <p className="text-sm text-text-secondary -mt-3 mb-4">
            Distribuição de status dos cards da squad
          </p>
          <ResponsiveContainer width="100%" height={260}>
            <PieChart>
              <Pie data={kanbanFlow} dataKey="value" nameKey="name" innerRadius={60} label>
                {kanbanFlow.map((_, i) => (
                  <Cell key={i} fill={CHART_COLORS[i % CHART_COLORS.length]} />
                ))}
              </Pie>
              <Tooltip
                contentStyle={{ background: "#282828", border: "none", borderRadius: 8 }}
              />
            </PieChart>
          </ResponsiveContainer>
        </Card>

        <Card title="GitLab Activity">
          <p className="text-sm text-text-secondary -mt-3 mb-4">Commits & Merge Requests</p>
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={gitlabActivity}>
              <XAxis dataKey="name" stroke="#b3b3b3" fontSize={12} />
              <YAxis stroke="#b3b3b3" fontSize={12} allowDecimals={false} />
              <Tooltip
                cursor={{ fill: "#282828" }}
                contentStyle={{ background: "#282828", border: "none", borderRadius: 8 }}
              />
              <Bar dataKey="value" fill="#1db954" radius={[4, 4, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </Card>
      </div>
    </div>
  );
}
