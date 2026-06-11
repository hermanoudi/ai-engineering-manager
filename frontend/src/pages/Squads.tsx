import { Link } from "react-router-dom";

import { PageHeader } from "../components/Layout";
import { Card, ErrorState, LoadingCard, StatusChip } from "../components/ui";
import { useCollaborators, useSquadMetrics } from "../hooks/queries";

export default function Squads() {
  const metrics = useSquadMetrics();
  const collaborators = useCollaborators();

  if (metrics.isPending || collaborators.isPending) return <LoadingCard lines={5} />;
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
  const members = collaborators.data;
  const healthy = data.kanban.blocked_cards === 0;

  return (
    <div>
      <PageHeader
        title="Minhas Squads"
        subtitle="Squads sob sua gestão e a saúde operacional de cada uma."
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 xl:grid-cols-3 gap-6">
        <Card>
          <div className="flex items-start justify-between">
            <div className="flex items-center gap-3">
              <span className="flex h-12 w-12 items-center justify-center rounded-card bg-primary/20">
                <span className="material-symbols-outlined text-primary">groups</span>
              </span>
              <div>
                <h3 className="text-xl font-semibold">Squad iQueijo</h3>
                <p className="tech-label">cards-squadiqueijo</p>
              </div>
            </div>
            <StatusChip tone={healthy ? "success" : "warning"}>
              {healthy ? "Saudável" : "Atenção"}
            </StatusChip>
          </div>

          <dl className="mt-6 grid grid-cols-3 gap-4 text-center">
            <div>
              <dt className="tech-label">Membros</dt>
              <dd className="mt-1 text-2xl font-bold">{members.length}</dd>
            </div>
            <div>
              <dt className="tech-label">Ativos</dt>
              <dd className="mt-1 text-2xl font-bold">{data.kanban.active_cards}</dd>
            </div>
            <div>
              <dt className="tech-label">Bloqueados</dt>
              <dd className="mt-1 text-2xl font-bold text-warning">
                {data.kanban.blocked_cards}
              </dd>
            </div>
          </dl>

          <div className="mt-6 flex items-center justify-between border-t border-surface-elevated pt-4">
            <div className="flex -space-x-2">
              {members.slice(0, 5).map((m) => (
                <span
                  key={m.email}
                  title={m.name || m.email}
                  className="flex h-8 w-8 items-center justify-center rounded-full bg-surface-elevated text-xs font-bold ring-2 ring-surface"
                >
                  {(m.name || m.email)[0].toUpperCase()}
                </span>
              ))}
            </div>
            <Link
              to="/membros"
              className="flex items-center gap-1 text-sm text-primary hover:text-primary-bright"
            >
              Ver membros
              <span className="material-symbols-outlined text-base">arrow_forward</span>
            </Link>
          </div>
        </Card>
      </div>
    </div>
  );
}
