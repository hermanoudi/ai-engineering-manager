import { Link } from "react-router-dom";

import { PageHeader } from "../components/Layout";
import { Card, DataTable, ErrorState, LoadingCard, StatusChip } from "../components/ui";
import { useCollaborators } from "../hooks/queries";

export default function Members() {
  const { data, isPending, isError, refetch } = useCollaborators();

  if (isPending) return <LoadingCard lines={6} />;
  if (isError) return <ErrorState onRetry={() => refetch()} />;

  return (
    <div>
      <PageHeader
        title="Membros da Squad"
        subtitle="Métricas individuais consolidadas por e-mail corporativo."
      />

      <Card>
        {data.length === 0 ? (
          <p className="text-text-secondary text-sm">
            Nenhum colaborador mapeado ainda. Os membros aparecem após o primeiro sync do
            Kanban ou evento do GitLab.
          </p>
        ) : (
          <DataTable
            headers={[
              "Colaborador",
              "Cards ativos",
              "Bloqueados",
              "Commits",
              "MRs",
              "Approvals",
              "Status",
            ]}
          >
            {data.map((c) => (
              <tr key={c.email} className="hover:bg-surface-elevated transition-colors">
                <td className="py-3 pr-4">
                  <Link to={`/membros/${encodeURIComponent(c.email)}`} className="group">
                    <p className="font-semibold group-hover:text-primary">
                      {c.name || c.email.split("@")[0]}
                    </p>
                    <p className="font-mono text-xs text-text-secondary">{c.email}</p>
                  </Link>
                </td>
                <td className="py-3 pr-4">{c.kanban.active_cards}</td>
                <td className="py-3 pr-4">{c.kanban.blocked_cards}</td>
                <td className="py-3 pr-4">{c.gitlab.commits}</td>
                <td className="py-3 pr-4">{c.gitlab.mrs_opened + c.gitlab.mrs_merged}</td>
                <td className="py-3 pr-4">{c.gitlab.approvals}</td>
                <td className="py-3">
                  {c.kanban.blocked_cards > 0 ? (
                    <StatusChip tone="warning">Atenção</StatusChip>
                  ) : (
                    <StatusChip tone="success">Em fluxo</StatusChip>
                  )}
                </td>
              </tr>
            ))}
          </DataTable>
        )}
      </Card>
    </div>
  );
}
