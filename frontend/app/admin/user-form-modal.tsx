"use client";

import { useEffect, useState } from "react";

export interface UserFormValues {
  email?: string;
  nome?: string;
  password?: string;
  plano?: string;
  plano_ativo_ate?: string | null;
  is_admin?: boolean;
}

interface AdminUser {
  id: number;
  email: string;
  nome: string;
  plano: string;
  plano_ativo_ate: string | null;
  is_admin: boolean;
}

export function UserFormModal({
  open,
  user,
  onCancel,
  onSubmit,
}: {
  open: boolean;
  user: AdminUser | null;
  onCancel: () => void;
  onSubmit: (values: UserFormValues) => void | Promise<void>;
}) {
  const isEdit = user !== null;
  const [email, setEmail] = useState("");
  const [nome, setNome] = useState("");
  const [password, setPassword] = useState("");
  const [plano, setPlano] = useState("free");
  const [planoAte, setPlanoAte] = useState("");
  const [isAdmin, setIsAdmin] = useState(false);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    if (!open) return;
    if (user) {
      setEmail(user.email);
      setNome(user.nome);
      setPassword("");
      setPlano(user.plano);
      setPlanoAte(user.plano_ativo_ate ? user.plano_ativo_ate.slice(0, 10) : "");
      setIsAdmin(user.is_admin);
    } else {
      setEmail("");
      setNome("");
      setPassword("");
      setPlano("free");
      setPlanoAte("");
      setIsAdmin(false);
    }
  }, [open, user]);

  if (!open) return null;

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setSubmitting(true);
    const values: UserFormValues = {
      nome,
      plano,
      plano_ativo_ate: planoAte || null,
      is_admin: isAdmin,
    };
    if (!isEdit) {
      values.email = email;
      values.password = password;
    } else if (password) {
      values.password = password;
    }
    await onSubmit(values);
    setSubmitting(false);
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
      <div className="fixed inset-0 bg-black/40 backdrop-blur-sm" onClick={onCancel} />
      <form
        onSubmit={handleSubmit}
        className="relative w-full max-w-md rounded-xl border border-neutral-200 bg-white p-6 shadow-xl dark:border-neutral-700 dark:bg-neutral-900"
      >
        <h3 className="text-base font-semibold">
          {isEdit ? `Editar ${user?.email}` : "Criar utilizador"}
        </h3>

        <div className="mt-4 space-y-3">
          {!isEdit && (
            <Field label="Email">
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className={inputCls}
              />
            </Field>
          )}

          <Field label={isEdit ? "Nova password (vazio = manter)" : "Password (≥ 8 chars)"}>
            <input
              type="text"
              required={!isEdit}
              minLength={isEdit ? undefined : 8}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className={inputCls}
              placeholder={isEdit ? "Deixar vazio para manter" : ""}
            />
          </Field>

          <Field label="Nome">
            <input
              type="text"
              value={nome}
              onChange={(e) => setNome(e.target.value)}
              className={inputCls}
            />
          </Field>

          <Field label="Plano">
            <select
              value={plano}
              onChange={(e) => setPlano(e.target.value)}
              className={inputCls}
            >
              <option value="free">free</option>
              <option value="pro">pro</option>
            </select>
          </Field>

          <Field label="Ativo até">
            <input
              type="date"
              value={planoAte}
              onChange={(e) => setPlanoAte(e.target.value)}
              className={inputCls}
            />
          </Field>

          <label className="flex items-center gap-2 text-sm">
            <input
              type="checkbox"
              checked={isAdmin}
              onChange={(e) => setIsAdmin(e.target.checked)}
            />
            Administrador
          </label>
        </div>

        <div className="mt-5 flex gap-3">
          <button
            type="button"
            onClick={onCancel}
            className="flex-1 rounded-lg border border-neutral-200 py-2 text-sm font-medium text-neutral-600 hover:bg-neutral-50 dark:border-neutral-700 dark:text-neutral-400 dark:hover:bg-neutral-800"
          >
            Cancelar
          </button>
          <button
            type="submit"
            disabled={submitting}
            className="flex-1 rounded-lg bg-neutral-900 py-2 text-sm font-medium text-white hover:bg-neutral-700 disabled:opacity-50 dark:bg-white dark:text-neutral-900 dark:hover:bg-neutral-200"
          >
            {submitting ? "A guardar..." : "Guardar"}
          </button>
        </div>
      </form>
    </div>
  );
}

const inputCls =
  "w-full rounded-lg border border-neutral-300 px-3 py-2 text-sm outline-none focus:border-neutral-500 dark:border-neutral-700 dark:bg-neutral-800";

function Field({ label, children }: { label: string; children: React.ReactNode }) {
  return (
    <div>
      <label className="block text-xs font-medium text-neutral-600 dark:text-neutral-400">
        {label}
      </label>
      <div className="mt-1">{children}</div>
    </div>
  );
}
