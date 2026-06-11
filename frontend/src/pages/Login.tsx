import { type FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";

import { Button, Input } from "../components/ui";
import { ApiError, api } from "../lib/api";
import { storeSession } from "../lib/auth";
import type { LoginResponse } from "../lib/types";

export default function Login() {
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function handleSubmit(event: FormEvent) {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      const resp = await api.post<LoginResponse>("/auth/login", { email, password });
      storeSession(resp.access_token, { email: resp.email, name: resp.name });
      navigate("/");
    } catch (err) {
      if (err instanceof ApiError && err.status === 401) {
        setError("E-mail ou senha inválidos.");
      } else {
        setError("Não foi possível conectar. Tente novamente.");
      }
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen flex items-center justify-center px-4">
      <div className="w-full max-w-md">
        <div className="flex flex-col items-center mb-8">
          <span className="material-symbols-outlined text-primary text-5xl">insights</span>
          <h1 className="mt-3 text-3xl font-extrabold tracking-tight">FlowControl AI</h1>
          <p className="tech-label mt-2">Engineering Insights Platform</p>
        </div>

        <form onSubmit={handleSubmit} className="bg-surface rounded-card p-8 space-y-5">
          <h2 className="text-xl font-semibold">Entrar</h2>

          <Input
            label="E-mail corporativo"
            icon="mail"
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="voce@empresa.com"
            required
          />
          <Input
            label="Senha"
            icon="lock"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="••••••••"
            required
          />

          {error && (
            <p className="flex items-center gap-2 text-sm text-error">
              <span className="material-symbols-outlined text-base">error</span>
              {error}
            </p>
          )}

          <Button type="submit" disabled={loading} className="w-full flex items-center justify-center gap-2">
            {loading ? "Entrando..." : "Acessar Painel"}
            <span className="material-symbols-outlined text-base">arrow_forward</span>
          </Button>
        </form>

        <p className="mt-6 text-center text-xs text-text-secondary">
          Acesso restrito a Engineering Managers e Tech Leads.
        </p>
      </div>
    </div>
  );
}
