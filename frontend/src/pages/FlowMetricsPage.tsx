import { useState } from "react";
import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { PageHeader } from "../components/Layout";
import { formatDateTime } from "../components/SyncBadge";
import { Card, DataTable, ErrorState, LoadingCard, MetricCard } from "../components/ui";
import { useFlowMetrics } from "../hooks/queries";

export default function FlowMetricsPage() {
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const { data, isPending, isError, refetch } = useFlowMetrics(
    start ? `${start}T00:00:00Z` : undefined,
    end ? `${end}T23:59:59Z` : undefined,
  );

  const dateInput =
    "bg-surface-elevated border border-transparent focus:border-primary focus:outline-none rounded px-3 py-2 text-sm text-white [color-scheme:dark]";

  return (
    <div>
      <div className="flex flex-wrap items-end justify-between gap-4 mb-2">
        <PageHeader
          title="Métricas de Fluxo"
          subtitle="Lead time e cycle time calculados a partir do Kanban."
        />
        <div className="mb-8 flex items-end gap-3">
          <label className="block">
            <span className="tech-label block mb-1">De</span>
            <input
              type="date"
              value={start}
              onChange={(e) => setStart(e.target.value)}
              className={dateInput}
            />
          </label>
          <label className="block">
            <span className="tech-label block mb-1">Até</span>
            <input
              type="date"
              value={end}
              onChange={(e) => setEnd(e.target.value)}
              className={dateInput}
            />
          </label>
        </div>
      </div>

      {isPending ? (
        <div className="space-y-6">
          <LoadingCard lines={2} />
          <LoadingCard lines={4} />
        </div>
      ) : isError ? (
        <ErrorState onRetry={() => refetch()} />
      ) : (
        <>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
            <MetricCard
              label="Cards concluídos"
              value={data.finished_cards}
              icon="task_alt"
              hint="no período selecionado"
            />
            <MetricCard
              label="Lead time médio"
              value={`${data.avg_lead_time_days}d`}
              icon="schedule"
              hint="criação → conclusão"
            />
            <MetricCard
              label="Cycle time médio"
              value={data.avg_cycle_time}
              icon="timer"
              hint="tempo de execução"
            />
          </div>

          <div className="mt-6">
            <Card title="Tempo de execução por card">
              {data.cards.length === 0 ? (
                <p className="text-sm text-text-secondary">
                  Nenhum card concluído no período.
                </p>
              ) : (
                <ResponsiveContainer width="100%" height={280}>
                  <LineChart data={data.cards}>
                    <CartesianGrid stroke="#282828" strokeDasharray="3 3" />
                    <XAxis dataKey="cod_card" stroke="#b3b3b3" fontSize={11} />
                    <YAxis stroke="#b3b3b3" fontSize={12} />
                    <Tooltip
                      contentStyle={{ background: "#282828", border: "none", borderRadius: 8 }}
                    />
                    <Line
                      type="monotone"
                      dataKey="execution_time"
                      name="Execução"
                      stroke="#1db954"
                      strokeWidth={2}
                      dot={{ fill: "#53e076" }}
                    />
                  </LineChart>
                </ResponsiveContainer>
              )}
            </Card>
          </div>

          <div className="mt-6">
            <Card title="Cards concluídos">
              {data.cards.length === 0 ? (
                <p className="text-sm text-text-secondary">Sem dados no período.</p>
              ) : (
                <DataTable headers={["Card", "Tipo", "Responsável", "Criado", "Concluído", "Execução"]}>
                  {data.cards.map((card) => (
                    <tr key={card.cod_card} className="hover:bg-surface-elevated transition-colors">
                      <td className="py-3 pr-4 font-mono text-xs">{card.cod_card}</td>
                      <td className="py-3 pr-4">{card.type || "—"}</td>
                      <td className="py-3 pr-4">{card.owner || card.email || "—"}</td>
                      <td className="py-3 pr-4">{formatDateTime(card.created_at)}</td>
                      <td className="py-3 pr-4">{formatDateTime(card.done_date)}</td>
                      <td className="py-3">{card.execution_time}</td>
                    </tr>
                  ))}
                </DataTable>
              )}
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
