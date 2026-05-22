"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ConfirmModal } from "../components/confirm-modal";
import { AdminDashboardOverview } from "./dashboard-overview";
import { UserFormModal, type UserFormValues } from "./user-form-modal";

const API_URL = "/api";

interface AdminUser {
  id: number;
  email: string;
  nome: string;
  plano: string;
  plano_ativo_ate: string | null;
  is_admin: boolean;
  criado_em: string | null;
}

interface AdminStats {
  total_users: number;
  total_pro: number;
  novos_7d: number;
  mrr_estimado_eur: number;
}

interface Me {
  id: number;
  is_admin: boolean;
}

const PER_PAGE = 20;

export default function AdminPage() {
  const router = useRouter();
  const [me, setMe] = useState<Me | null>(null);
  const [authChecked, setAuthChecked] = useState(false);

  const [users, setUsers] = useState<AdminUser[]>([]);
  const [total, setTotal] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const [stats, setStats] = useState<AdminStats | null>(null);

  const [editing, setEditing] = useState<AdminUser | null>(null);
  const [creating, setCreating] = useState(false);
  const [deleteUser, setDeleteUser] = useState<AdminUser | null>(null);
  const [toast, setToast] = useState<{ msg: string; kind: "ok" | "err" } | null>(null);

  // Auth gate
  useEffect(() => {
    fetch(`${API_URL}/auth/me`, { credentials: "include" })
      .then((r) => (r.ok ? r.json() : null))
      .then((data: Me | null) => {
        setMe(data);
        if (!data || !data.is_admin) {
          router.replace("/");
        }
      })
      .finally(() => setAuthChecked(true));
  }, [router]);

  // Debounce search
  useEffect(() => {
    const t = setTimeout(() => {
      setDebouncedSearch(search);
      setPage(1);
    }, 300);
    return () => clearTimeout(t);
  }, [search]);

  const loadUsers = () => {
    if (!me?.is_admin) return;
    setLoading(true);
    const params = new URLSearchParams({
      page: String(page),
      per_page: String(PER_PAGE),
    });
    if (debouncedSearch) params.set("search", debouncedSearch);
    fetch(`${API_URL}/admin/users?${params}`, { credentials: "include" })
      .then((r) => r.json())
      .then((data) => {
        setUsers(data.users);
        setTotal(data.total);
      })
      .finally(() => setLoading(false));
  };

  const loadStats = () => {
    if (!me?.is_admin) return;
    fetch(`${API_URL}/admin/stats`, { credentials: "include" })
      .then((r) => r.json())
      .then(setStats);
  };

  useEffect(() => {
    loadUsers();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [me, page, debouncedSearch]);

  useEffect(() => {
    loadStats();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [me]);

  function showToast(msg: string, kind: "ok" | "err" = "ok") {
    setToast({ msg, kind });
    setTimeout(() => setToast(null), 3000);
  }

  async function saveUser(values: UserFormValues, id?: number) {
    const method = id ? "PATCH" : "POST";
    const url = id ? `${API_URL}/admin/users/${id}` : `${API_URL}/admin/users`;
    const res = await fetch(url, {
      method,
      credentials: "include",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(values),
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      showToast(data.detail || "Erro a guardar", "err");
      return;
    }
    setEditing(null);
    setCreating(false);
    showToast(id ? "Atualizado" : "Criado");
    loadUsers();
    loadStats();
  }

  async function offerPro(u: AdminUser) {
    const ate = new Date();
    ate.setFullYear(ate.getFullYear() + 1);
    await saveUser(
      { plano: "pro", plano_ativo_ate: ate.toISOString().slice(0, 10) },
      u.id,
    );
  }

  async function doDelete() {
    if (!deleteUser) return;
    const res = await fetch(`${API_URL}/admin/users/${deleteUser.id}`, {
      method: "DELETE",
      credentials: "include",
    });
    setDeleteUser(null);
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      showToast(data.detail || "Erro a apagar", "err");
      return;
    }
    showToast("Apagado");
    loadUsers();
    loadStats();
  }

  if (!authChecked) {
    return <div className="mx-auto max-w-5xl px-4 py-16 text-center text-neutral-500">A carregar...</div>;
  }
  if (!me?.is_admin) {
    return null;
  }

  const totalPages = Math.ceil(total / PER_PAGE) || 1;

  return (
    <div className="mx-auto max-w-6xl px-4 py-8">
      <div className="flex items-center justify-between">
        <h1 className="text-2xl font-bold">Admin</h1>
        <div className="flex gap-2">
          <Link
            href="/admin/crawler"
            className="rounded-lg border border-neutral-200 px-3 py-1.5 text-sm hover:bg-neutral-50 dark:border-neutral-700 dark:hover:bg-neutral-800"
          >
            Crawler
          </Link>
          <Link
            href="/admin/logs"
            className="rounded-lg border border-neutral-200 px-3 py-1.5 text-sm hover:bg-neutral-50 dark:border-neutral-700 dark:hover:bg-neutral-800"
          >
            Logs
          </Link>
          <Link
            href="/admin/audit"
            className="rounded-lg border border-neutral-200 px-3 py-1.5 text-sm hover:bg-neutral-50 dark:border-neutral-700 dark:hover:bg-neutral-800"
          >
            Auditoria
          </Link>
          <button
            onClick={() => setCreating(true)}
            className="rounded-lg bg-neutral-900 px-3 py-1.5 text-sm font-medium text-white hover:bg-neutral-700 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
          >
            + Criar utilizador
          </button>
        </div>
      </div>

      <div className="mt-6">
        <AdminDashboardOverview />
      </div>

      {stats && (
        <div className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
          <Kpi label="Utilizadores" value={stats.total_users} />
          <Kpi label="Pro ativos" value={stats.total_pro} />
          <Kpi label="Novos 7d" value={stats.novos_7d} />
          <Kpi label="MRR estimado" value={`€${stats.mrr_estimado_eur.toFixed(2)}`} />
        </div>
      )}

      <h2 className="mt-8 text-lg font-semibold">Gestão de utilizadores</h2>

      <div className="mt-6">
        <input
          type="text"
          placeholder="Procurar por email ou nome…"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm outline-none focus:border-neutral-500 dark:border-neutral-700 dark:bg-neutral-900"
        />
      </div>

      <div className="mt-4 overflow-x-auto rounded-lg border border-neutral-200 dark:border-neutral-800">
        <table className="w-full text-sm">
          <thead className="bg-neutral-50 text-left text-xs uppercase text-neutral-500 dark:bg-neutral-900">
            <tr>
              <th className="px-3 py-2">Email</th>
              <th className="px-3 py-2">Nome</th>
              <th className="px-3 py-2">Plano</th>
              <th className="px-3 py-2">Ativo até</th>
              <th className="px-3 py-2">Criado</th>
              <th className="px-3 py-2"></th>
            </tr>
          </thead>
          <tbody>
            {loading ? (
              <tr><td colSpan={6} className="px-3 py-8 text-center text-neutral-400">A carregar...</td></tr>
            ) : users.length === 0 ? (
              <tr><td colSpan={6} className="px-3 py-8 text-center text-neutral-400">Sem resultados</td></tr>
            ) : (
              users.map((u) => (
                <tr key={u.id} className="border-t border-neutral-200 dark:border-neutral-800">
                  <td className="px-3 py-2 font-mono text-xs">
                    {u.email}
                    {u.is_admin && (
                      <span className="ml-2 rounded bg-violet-100 px-1.5 py-0.5 text-[10px] font-bold text-violet-700 dark:bg-violet-900 dark:text-violet-300">
                        ADMIN
                      </span>
                    )}
                  </td>
                  <td className="px-3 py-2">{u.nome || <span className="text-neutral-400">—</span>}</td>
                  <td className="px-3 py-2">
                    {u.plano === "pro" ? (
                      <span className="rounded bg-amber-100 px-1.5 py-0.5 text-[10px] font-bold text-amber-700 dark:bg-amber-900 dark:text-amber-300">
                        PRO
                      </span>
                    ) : (
                      <span className="text-neutral-400">free</span>
                    )}
                  </td>
                  <td className="px-3 py-2 text-neutral-500">
                    {u.plano_ativo_ate ? u.plano_ativo_ate.slice(0, 10) : <span className="text-neutral-300">—</span>}
                  </td>
                  <td className="px-3 py-2 text-neutral-500">
                    {u.criado_em ? u.criado_em.slice(0, 10) : "—"}
                  </td>
                  <td className="px-3 py-2 text-right">
                    <div className="flex justify-end gap-2">
                      {u.plano !== "pro" && (
                        <button
                          onClick={() => offerPro(u)}
                          className="text-xs text-amber-700 hover:underline dark:text-amber-400"
                        >
                          Oferecer Pro
                        </button>
                      )}
                      <button
                        onClick={() => setEditing(u)}
                        className="text-xs text-neutral-600 hover:underline dark:text-neutral-400"
                      >
                        Editar
                      </button>
                      {u.id !== me.id && (
                        <button
                          onClick={() => setDeleteUser(u)}
                          className="text-xs text-red-600 hover:underline"
                        >
                          Apagar
                        </button>
                      )}
                    </div>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      <div className="mt-4 flex items-center justify-between text-sm text-neutral-500">
        <span>{total} utilizador{total !== 1 ? "es" : ""}</span>
        <div className="flex gap-2">
          <button
            disabled={page <= 1}
            onClick={() => setPage((p) => p - 1)}
            className="rounded border border-neutral-200 px-2 py-1 disabled:opacity-30 dark:border-neutral-700"
          >
            ← Anterior
          </button>
          <span className="px-2 py-1">{page} / {totalPages}</span>
          <button
            disabled={page >= totalPages}
            onClick={() => setPage((p) => p + 1)}
            className="rounded border border-neutral-200 px-2 py-1 disabled:opacity-30 dark:border-neutral-700"
          >
            Seguinte →
          </button>
        </div>
      </div>

      <UserFormModal
        open={creating || editing !== null}
        user={editing}
        onCancel={() => { setCreating(false); setEditing(null); }}
        onSubmit={(values) => saveUser(values, editing?.id)}
      />

      <ConfirmModal
        open={deleteUser !== null}
        title="Apagar utilizador"
        message={`Apagar ${deleteUser?.email}? Todas as coleções, notas e alertas serão removidos.`}
        confirmLabel="Apagar"
        danger
        onConfirm={doDelete}
        onCancel={() => setDeleteUser(null)}
      />

      {toast && (
        <div
          className={`fixed bottom-6 right-6 rounded-lg px-4 py-2 text-sm text-white shadow-lg ${
            toast.kind === "ok" ? "bg-neutral-900" : "bg-red-600"
          }`}
        >
          {toast.msg}
        </div>
      )}
    </div>
  );
}

function Kpi({ label, value }: { label: string; value: number | string }) {
  return (
    <div className="rounded-lg border border-neutral-200 px-4 py-3 dark:border-neutral-800">
      <p className="text-xs uppercase text-neutral-500">{label}</p>
      <p className="mt-1 text-2xl font-bold">{value}</p>
    </div>
  );
}
