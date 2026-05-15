"use client";

import Link from "next/link";

type FeatureKind = "note" | "collection";

const FEATURE_LABEL: Record<FeatureKind, { noun: string; verb: string }> = {
  note: { noun: "Notas privadas", verb: "escrever notas privadas" },
  collection: { noun: "Coleções", verb: "guardar em coleções" },
};

/**
 * CTA shown to anonymous users on Pro-only features.
 * Links to login with `next` pointing back to the current acórdão page.
 */
export function LoginCta({
  acordaoId,
  feature,
  variant = "inline",
}: {
  acordaoId: string;
  feature: FeatureKind;
  variant?: "inline" | "embedded";
}) {
  const { verb } = FEATURE_LABEL[feature];
  const href = `/auth/login?next=${encodeURIComponent(`/acordao/${acordaoId}`)}`;

  if (variant === "embedded") {
    return (
      <p className="mt-3 text-sm text-neutral-600 dark:text-neutral-400">
        <Link
          href={href}
          className="rounded font-medium text-neutral-900 underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-white dark:focus-visible:ring-white"
        >
          Inicia sessão
        </Link>{" "}
        para {verb}.
      </p>
    );
  }

  return (
    <section className="mt-6 rounded-xl border border-dashed border-neutral-300 p-4 dark:border-neutral-700">
      <p className="text-sm text-neutral-600 dark:text-neutral-400">
        <Link
          href={href}
          className="rounded font-medium text-neutral-900 underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-white dark:focus-visible:ring-white"
        >
          Inicia sessão
        </Link>{" "}
        para {verb}.
      </p>
    </section>
  );
}

/**
 * CTA shown to free authenticated users on Pro-only features.
 * Links to /pro for upgrade.
 */
export function UpgradeCta({
  feature,
  variant = "inline",
}: {
  feature: FeatureKind;
  variant?: "inline" | "embedded";
}) {
  const { noun } = FEATURE_LABEL[feature];

  const body = (
    <p className="text-sm text-neutral-600 dark:text-neutral-400">
      <span className="font-medium text-neutral-900 dark:text-white">{noun}</span>{" "}
      — funcionalidade Pro (€2/mês).{" "}
      <Link
        href="/pro"
        className="rounded font-medium text-neutral-900 underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:text-white dark:focus-visible:ring-white"
      >
        Saber mais
      </Link>
    </p>
  );

  if (variant === "embedded") return <div className="mt-3">{body}</div>;

  return (
    <section className="mt-6 rounded-xl border border-dashed border-neutral-300 p-4 dark:border-neutral-700">
      {body}
    </section>
  );
}
