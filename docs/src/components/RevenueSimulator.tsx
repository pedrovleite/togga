import React, { useState, useMemo } from 'react';
import {
  AreaChart, Area, BarChart, Bar, LineChart, Line,
  XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer,
} from 'recharts';

const STRIPE_PERCENT = 0.014;
const STRIPE_FIXED = 0.25;
const IVA_RATE = 0.23;
const CUSTO_FIXO = 17.17; // VPS+DB €17 + domínio €2/ano
const CUSTO_INICIAL = 300; // criação de empresa + conta bancária

function netRevenue(price: number): number {
  const semIva = price / (1 + IVA_RATE);
  return semIva - (price * STRIPE_PERCENT + STRIPE_FIXED);
}

interface SimParams {
  precoPro: number;
  precoEstudante: number;
  inicialPro: number;
  inicialEst: number;
  crescimentoPro: number;   // % de novos subscritores por mês sobre o total actual
  crescimentoEst: number;
  churnMensal: number;
  meses: number;
}

function simulate(p: SimParams) {
  const data = [];
  let paidPro = p.inicialPro;
  let paidEst = p.inicialEst;

  for (let m = 1; m <= p.meses; m++) {
    paidPro = Math.max(0, Math.round(paidPro * (1 + (p.crescimentoPro - p.churnMensal) / 100)));
    paidEst = Math.max(0, Math.round(paidEst * (1 + (p.crescimentoEst - p.churnMensal) / 100)));

    const totalPaid = paidPro + paidEst;
    const receitaLiquida = paidPro * netRevenue(p.precoPro) + paidEst * netRevenue(p.precoEstudante);
    const receitaBruta = paidPro * p.precoPro + paidEst * p.precoEstudante;
    const lucro = receitaLiquida - CUSTO_FIXO;

    const prev = data[data.length - 1];
    const acumLucro = Math.round((prev?.acumLucro ?? -CUSTO_INICIAL) + lucro);
    data.push({
      mes: `M${m}`,
      totalPaid,
      paidPro,
      paidEst,
      receitaBruta: Math.round(receitaBruta),
      receitaLiquida: Math.round(receitaLiquida),
      lucro: Math.round(lucro),
      custos: Math.round(CUSTO_FIXO),
      acumLucro,
    });
  }
  return data;
}

function Slider({ label, value, onChange, min, max, step, unit = '' }: {
  label: string; value: number; onChange: (v: number) => void;
  min: number; max: number; step: number; unit?: string;
}) {
  return (
    <div style={{ marginBottom: 14 }}>
      <label style={{ fontSize: 13, display: 'flex', justifyContent: 'space-between', marginBottom: 4 }}>
        <span>{label}</span>
        <strong>{value}{unit}</strong>
      </label>
      <input
        type="range" min={min} max={max} step={step} value={value}
        onChange={e => onChange(Number(e.target.value))}
        style={{ width: '100%' }}
      />
    </div>
  );
}

export default function RevenueSimulator() {
  const [p, setP] = useState<SimParams>({
    precoPro: 3.90,
    precoEstudante: 1.50,
    inicialPro: 10,
    inicialEst: 5,
    crescimentoPro: 10,
    crescimentoEst: 10,
    churnMensal: 3,
    meses: 24,
  });

  const set = (key: keyof SimParams) => (v: number) =>
    setP(prev => ({ ...prev, [key]: v }));

  const data = useMemo(() => simulate(p), [p]);
  const last = data[data.length - 1];
  const lucroColor = (last?.lucro || 0) >= 0 ? '#16a34a' : '#dc2626';

  return (
    <div>
      {/* Controlos */}
      <div style={{
        display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 32,
        marginBottom: 32, padding: 24, borderRadius: 12,
        border: '1px solid var(--ifm-color-emphasis-300)',
      }}>
        <div>
          <h4 style={{ marginTop: 0 }}>Preços</h4>
          <Slider label="Pro" value={p.precoPro} onChange={set('precoPro')} min={1} max={8} step={0.5} unit="€/mês" />
          <Slider label="Estudante" value={p.precoEstudante} onChange={set('precoEstudante')} min={0.5} max={8} step={0.5} unit="€/mês" />
        </div>
        <div>
          <h4 style={{ marginTop: 0 }}>Subscritores iniciais</h4>
          <Slider label="Pro (início)" value={p.inicialPro} onChange={set('inicialPro')} min={1} max={200} step={1} unit="" />
          <Slider label="Estudante (início)" value={p.inicialEst} onChange={set('inicialEst')} min={0} max={200} step={1} unit="" />
        </div>
        <div>
          <h4 style={{ marginTop: 0 }}>Crescimento mensal</h4>
          <Slider label="Crescimento Pro" value={p.crescimentoPro} onChange={set('crescimentoPro')} min={1} max={50} step={1} unit="%" />
          <Slider label="Crescimento Estudante" value={p.crescimentoEst} onChange={set('crescimentoEst')} min={0} max={50} step={1} unit="%" />
          <Slider label="Churn mensal" value={p.churnMensal} onChange={set('churnMensal')} min={0.5} max={15} step={0.5} unit="%" />
          <Slider label="Horizonte" value={p.meses} onChange={set('meses')} min={6} max={36} step={1} unit=" meses" />
        </div>
      </div>

      {/* KPIs */}
      <div style={{
        display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: 16, marginBottom: 32,
      }}>
        {[
          { label: 'Subscritores', value: last?.totalPaid?.toLocaleString('pt-PT'), color: '#6366f1' },
          { label: 'MRR bruto', value: `${last?.receitaBruta?.toLocaleString('pt-PT')}€`, color: '#8b5cf6' },
          { label: 'MRR líquido', value: `${last?.receitaLiquida?.toLocaleString('pt-PT')}€`, color: '#0891b2' },
          { label: 'Lucro/mês', value: `${last?.lucro?.toLocaleString('pt-PT')}€`, color: lucroColor },
        ].map(kpi => (
          <div key={kpi.label} style={{
            padding: 16, borderRadius: 10, textAlign: 'center',
            border: '1px solid var(--ifm-color-emphasis-200)',
            background: 'var(--ifm-color-emphasis-100)',
          }}>
            <div style={{ fontSize: 12, color: 'var(--ifm-color-emphasis-600)', marginBottom: 4 }}>{kpi.label}</div>
            <div style={{ fontSize: 22, fontWeight: 700, color: kpi.color }}>{kpi.value}</div>
            <div style={{ fontSize: 11, color: 'var(--ifm-color-emphasis-500)' }}>mês {p.meses}</div>
          </div>
        ))}
      </div>

      {/* Gráfico: Receita e Lucro */}
      <h3>Receita e Lucro Mensal</h3>
      <ResponsiveContainer width="100%" height={320}>
        <AreaChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="mes" fontSize={11} />
          <YAxis fontSize={11} unit="€" />
          <Tooltip formatter={(v: number) => `${v.toLocaleString('pt-PT')}€`} />
          <Legend />
          <Area type="monotone" dataKey="receitaBruta" name="MRR bruto" stroke="#6366f1" fill="#6366f1" fillOpacity={0.1} />
          <Area type="monotone" dataKey="receitaLiquida" name="MRR líquido" stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.1} />
          <Area type="monotone" dataKey="lucro" name="Lucro" stroke="#16a34a" fill="#16a34a" fillOpacity={0.15} />
          <Line type="monotone" dataKey="custos" name="Custos fixos" stroke="#dc2626" strokeDasharray="5 5" dot={false} />
        </AreaChart>
      </ResponsiveContainer>

      {/* Gráfico: Subscritores */}
      <h3 style={{ marginTop: 32 }}>Subscritores por Plano</h3>
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="mes" fontSize={11} />
          <YAxis fontSize={11} />
          <Tooltip />
          <Legend />
          <Bar dataKey="paidPro" name="Pro" stackId="a" fill="#6366f1" />
          <Bar dataKey="paidEst" name="Estudante" stackId="a" fill="#f59e0b" />
        </BarChart>
      </ResponsiveContainer>

      {/* Gráfico: Lucro acumulado */}
      <h3 style={{ marginTop: 32 }}>Lucro Acumulado</h3>
      <ResponsiveContainer width="100%" height={280}>
        <AreaChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="mes" fontSize={11} />
          <YAxis fontSize={11} unit="€" />
          <Tooltip formatter={(v: number) => `${v.toLocaleString('pt-PT')}€`} />
          <Area type="monotone" dataKey="acumLucro" name="Lucro acumulado" stroke="#16a34a" fill="#16a34a" fillOpacity={0.15} />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
