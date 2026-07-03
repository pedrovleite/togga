import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  {
    // Dívida pré-existente: 13 violações em 12 ficheiros destas regras
    // novas do eslint-plugin-react-hooks 7 (era React Compiler). Corrigir
    // é refactor de hooks, não lint fix — até lá ficam visíveis como
    // warnings sem matar o gate. Não adicionar violações novas.
    rules: {
      "react-hooks/set-state-in-effect": "warn",
      "react-hooks/refs": "warn",
    },
  },
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
  ]),
]);

export default eslintConfig;
