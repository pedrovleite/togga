"use client";

import * as Dialog from "@radix-ui/react-dialog";
import type { ReactNode } from "react";

export const Overlay = Dialog.Root;
export const OverlayTrigger = Dialog.Trigger;
export const OverlayClose = Dialog.Close;

export function OverlayContent({
  children,
  title,
  className = "",
}: {
  children: ReactNode;
  title: string;
  className?: string;
}) {
  return (
    <Dialog.Portal>
      <Dialog.Overlay className="fixed inset-0 z-40 bg-neutral-900/40 data-[state=open]:animate-in data-[state=open]:fade-in-0 data-[state=closed]:animate-out data-[state=closed]:fade-out-0" />
      <Dialog.Content
        className={[
          "fixed z-50 rounded-xl border border-neutral-200 bg-white p-4 shadow-lg",
          "dark:border-neutral-700 dark:bg-neutral-900",
          "inset-x-4 bottom-4 max-h-[80vh] overflow-y-auto",
          "sm:bottom-auto sm:inset-x-auto sm:left-1/2 sm:top-1/2 sm:-translate-x-1/2 sm:-translate-y-1/2",
          "sm:max-w-lg sm:w-[28rem]",
          "focus:outline-none focus-visible:ring-2 focus-visible:ring-neutral-900 dark:focus-visible:ring-white",
          className,
        ].join(" ")}
      >
        <Dialog.Title className="text-xs font-semibold uppercase tracking-wider text-neutral-500">
          {title}
        </Dialog.Title>
        {children}
      </Dialog.Content>
    </Dialog.Portal>
  );
}
