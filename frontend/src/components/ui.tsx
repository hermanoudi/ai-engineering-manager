import type { ButtonHTMLAttributes, InputHTMLAttributes, ReactNode } from "react";

type ButtonVariant = "primary" | "secondary" | "ghost";

const buttonStyles: Record<ButtonVariant, string> = {
  primary:
    "bg-primary text-on-primary hover:bg-primary-bright font-bold rounded-full",
  secondary:
    "bg-transparent border border-white text-white hover:bg-surface-elevated rounded-full",
  ghost:
    "bg-transparent text-text-secondary hover:text-white hover:bg-surface-elevated rounded-full",
};

export function Button({
  variant = "primary",
  className = "",
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement> & { variant?: ButtonVariant }) {
  return (
    <button
      className={`px-6 py-2.5 text-sm transition-colors disabled:opacity-50 disabled:cursor-not-allowed ${buttonStyles[variant]} ${className}`}
      {...props}
    />
  );
}

export function Card({
  title,
  children,
  className = "",
  action,
}: {
  title?: string;
  children: ReactNode;
  className?: string;
  action?: ReactNode;
}) {
  return (
    <section className={`bg-surface rounded-card p-6 ${className}`}>
      {(title || action) && (
        <header className="flex items-center justify-between mb-4">
          {title && <h3 className="text-xl font-semibold">{title}</h3>}
          {action}
        </header>
      )}
      {children}
    </section>
  );
}

export function Input({
  label,
  icon,
  className = "",
  ...props
}: InputHTMLAttributes<HTMLInputElement> & { label?: string; icon?: string }) {
  return (
    <label className="block">
      {label && <span className="tech-label block mb-2">{label}</span>}
      <div className="relative">
        {icon && (
          <span className="material-symbols-outlined absolute left-3 top-1/2 -translate-y-1/2 text-text-secondary">
            {icon}
          </span>
        )}
        <input
          className={`w-full bg-surface-elevated border border-transparent focus:border-primary focus:outline-none rounded px-4 py-3 text-sm text-white placeholder:text-text-secondary ${icon ? "pl-10" : ""} ${className}`}
          {...props}
        />
      </div>
    </label>
  );
}

type ChipTone = "success" | "warning" | "error" | "neutral";

const chipTones: Record<ChipTone, string> = {
  success: "bg-success/20 text-success",
  warning: "bg-warning/20 text-warning",
  error: "bg-error/20 text-error",
  neutral: "bg-surface-elevated text-text-secondary",
};

export function StatusChip({ tone, children }: { tone: ChipTone; children: ReactNode }) {
  return (
    <span
      className={`inline-flex items-center gap-1 rounded-full px-3 py-1 font-mono text-[10px] font-medium uppercase tracking-[0.05em] ${chipTones[tone]}`}
    >
      {children}
    </span>
  );
}

export function DataTable({
  headers,
  children,
}: {
  headers: string[];
  children: ReactNode;
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-sm">
        <thead>
          <tr>
            {headers.map((h) => (
              <th key={h} className="tech-label pb-3 pr-4">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="divide-y divide-surface-elevated">{children}</tbody>
      </table>
    </div>
  );
}

export function Skeleton({ className = "" }: { className?: string }) {
  return <div className={`animate-pulse rounded bg-surface-elevated ${className}`} />;
}

export function LoadingCard({ lines = 3 }: { lines?: number }) {
  return (
    <div className="bg-surface rounded-card p-6 space-y-3">
      {Array.from({ length: lines }, (_, i) => (
        <Skeleton key={i} className={`h-4 ${i === 0 ? "w-1/3" : "w-full"}`} />
      ))}
    </div>
  );
}

export function ErrorState({
  message,
  onRetry,
}: {
  message?: string;
  onRetry?: () => void;
}) {
  return (
    <div className="bg-surface rounded-card p-8 text-center">
      <span className="material-symbols-outlined text-error text-4xl">error</span>
      <p className="mt-2 text-text-secondary">{message ?? "Falha ao carregar os dados."}</p>
      {onRetry && (
        <Button variant="secondary" className="mt-4" onClick={onRetry}>
          Tentar novamente
        </Button>
      )}
    </div>
  );
}

export function MetricCard({
  label,
  value,
  icon,
  hint,
}: {
  label: string;
  value: string | number;
  icon: string;
  hint?: string;
}) {
  return (
    <div className="bg-surface rounded-card p-6">
      <div className="flex items-center justify-between">
        <span className="tech-label">{label}</span>
        <span className="material-symbols-outlined text-primary">{icon}</span>
      </div>
      <p className="mt-3 text-4xl font-extrabold tracking-tight">{value}</p>
      {hint && <p className="mt-1 text-xs text-text-secondary">{hint}</p>}
    </div>
  );
}
