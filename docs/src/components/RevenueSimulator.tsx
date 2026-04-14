import React, { useState, useMemo } from 'react';
import {
  LineChart, Line, BarChart, Bar, XAxis, YAxis, CartesianGrid,
  Tooltip, Legend, ResponsiveContainer, Area, AreaChart,
} from 'recharts';

const STRIPE_PERCENT = 0.014;
const STRIPE_FIXED = 0.25;
const IVA_RATE = 0.23;

function netRevenue(price: number): number {
  const semIva = price / (1 + IVA_RATE);
  return semIva - (price * STRIPE_PERCENT + STRIPE_FIXED);
}

interface SimParams {
  precoPro: number;
  precoEstudante: number;
  precoEquipa: number;
  custoFixo: number;
  freeGrowth: number; // free users gained per month
  conversionRate: number; // % free -> paid
  mixPro: number; // % of paid that are Pro
  mixEstudante: number;
  mixEquipa: number;
  churnMensal: number;
  meses: number;
}

function simulate(p: SimParams) {
  const data = [];
  let freeUsers = 0;
  let paidPro = 0;
  let paidEst = 0;
  let paidEquipa = 0;

  for (let m = 1; m <= p.meses; m++) {
    freeUsers += p.freeGrowth;

    const newPaid = Math.round(freeUsers * (p.conversionRate / 100) / p.meses * 2);
    paidPro += Math.round(newPaid * (p.mixPro / 100));
    paidEst += Math.round(newPaid * (p.mixEstudante / 100));
    paidEquipa += Math.round(newPaid * (p.mixEquipa / 100));

    // Apply churn
    paidPro = Math.max(0, Math.round(paidPro * (1 - p.churnMensal / 100)));
    paidEst = Math.max(0, Math.round(paidEst * (1 - p.churnMensal / 100)));
    paidEquipa = Math.max(0, Math.round(paidEquipa * (1 - p.churnMensal / 100)));

    const totalPaid = paidPro + paidEst + paidEquipa;

    const receitaPro = paidPro * netRevenue(p.precoPro);
    const receitaEst = paidEst * netRevenue(p.precoEstudante);
    const receitaEquipa = paidEquipa * netRevenue(p.precoEquipa);
    const receitaBruta = paidPro * p.precoPro + paidEst * p.precoEstudante + paidEquipa * p.precoEquipa;
    const iva = receitaBruta - receitaBruta / (1 + IVA_RATE);
    const receitaLiquida = receitaPro + receitaEst + receitaEquipa;
    const lucro = receitaLiquida - p.custoFixo;

    const prevAcum = data.length > 0 ? data[data.length - 1] : null;
    const acumReceita = (prevAcum?.acumReceita || 0) + receitaBruta;
    const acumLiquida = (prevAcum?.acumLiquida || 0) + receitaLiquida;
    const acumCustos = (prevAcum?.acumCustos || 0) + p.custoFixo;
    const acumLucro = (prevAcum?.acumLucro || 0) + lucro;

    data.push({
      mes: `M${m}`,
      freeUsers,
      totalPaid,
      paidPro,
      paidEst,
      paidEquipa,
      receitaBruta: Math.round(receitaBruta),
      iva: Math.round(iva),
      receitaLiquida: Math.round(receitaLiquida),
      custos: Math.round(p.custoFixo),
      lucro: Math.round(lucro),
      acumReceita: Math.round(acumReceita),
      acumLiquida: Math.round(acumLiquida),
      acumCustos: Math.round(acumCustos),
      acumLucro: Math.round(acumLucro),
    });
  }
  return data;
}

function Slider({ label, value, onChange, min, max, step, unit = '' }: {
  label: string; value: number; onChange: (v: number) => void;
  min: number; max: number; step: number; unit?: string;
}) {
  return (
    <div style={{ marginBottom: 12 }}>
      <label style={{ fontSize: 13, display: 'flex', justifyContent: 'space-between' }}>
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
  const [params, setParams] = useState<SimParams>({
    precoPro: 3.90,
    precoEstudante: 1.50,
    precoEquipa: 3.50,
    custoFixo: 83,
    freeGrowth: 400,
    conversionRate: 7,
    mixPro: 60,
    mixEstudante: 25,
    mixEquipa: 15,
    churnMensal: 3,
    meses: 24,
  });

  const set = (key: keyof SimParams) => (v: number) =>
    setParams(p => ({ ...p, [key]: v }));

  const data = useMemo(() => simulate(params), [params]);
  const last = data[data.length - 1];

  return (
    <div>
      <div style={{
        display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 24,
        marginBottom: 32, padding: 20, borderRadius: 12,
        border: '1px solid var(--ifm-color-emphasis-300)',
      }}>
        <div>
          <h4 style={{ marginTop: 0 }}>Precos</h4>
          <Slider label="Pro" value={params.precoPro} onChange={set('precoPro')} min={1} max={10} step={0.1} unit="€/mes" />
          <Slider label="Estudante" value={params.precoEstudante} onChange={set('precoEstudante')} min={0.5} max={5} step={0.1} unit="€/mes" />
          <Slider label="Equipa" value={params.precoEquipa} onChange={set('precoEquipa')} min={1} max={10} step={0.1} unit="€/user/mes" />
          <Slider label="Custos fixos" value={params.custoFixo} onChange={set('custoFixo')} min={5} max={100} step={1} unit="€/mes" />
        </div>
        <div>
          <h4 style={{ marginTop: 0 }}>Mercado</h4>
          <Slider label="Crescimento free users" value={params.freeGrowth} onChange={set('freeGrowth')} min={50} max={2000} step={50} unit="/mes" />
          <Slider label="Conversao free→paid" value={params.conversionRate} onChange={set('conversionRate')} min={1} max={50} step={0.5} unit="%" />
          <Slider label="Churn mensal" value={params.churnMensal} onChange={set('churnMensal')} min={0.5} max={15} step={0.5} unit="%" />
          <Slider label="Horizonte" value={params.meses} onChange={set('meses')} min={6} max={36} step={1} unit=" meses" />
        </div>
        <div>
          <h4 style={{ marginTop: 0 }}>Mix de planos (% pagantes)</h4>
          <Slider label="Pro" value={params.mixPro} onChange={set('mixPro')} min={0} max={100} step={5} unit="%" />
          <Slider label="Estudante" value={params.mixEstudante} onChange={set('mixEstudante')} min={0} max={100} step={5} unit="%" />
          <Slider label="Equipa" value={params.mixEquipa} onChange={set('mixEquipa')} min={0} max={100} step={5} unit="%" />
        </div>
        <div style={{
          display: 'flex', flexDirection: 'column', justifyContent: 'center',
          padding: 16, borderRadius: 8,
          background: 'var(--ifm-color-emphasis-100)',
        }}>
          <h4 style={{ marginTop: 0 }}>Projecao mes {params.meses}</h4>
          <div style={{ fontSize: 14, lineHeight: 1.8 }}>
            <div>Free users: <strong>{last?.freeUsers?.toLocaleString('pt-PT')}</strong></div>
            <div>Subscritores pagantes: <strong>{last?.totalPaid?.toLocaleString('pt-PT')}</strong></div>
            <div>MRR bruto: <strong>{last?.receitaBruta?.toLocaleString('pt-PT')}€</strong></div>
            <div>IVA (23%): <strong style={{ color: '#dc2626' }}>-{last?.iva?.toLocaleString('pt-PT')}€</strong></div>
            <div>MRR liquido (s/ IVA, s/ Stripe): <strong>{last?.receitaLiquida?.toLocaleString('pt-PT')}€</strong></div>
            <div style={{ fontSize: 18, marginTop: 8 }}>
              Lucro mensal: <strong style={{ color: (last?.lucro || 0) >= 0 ? '#16a34a' : '#dc2626' }}>
                {last?.lucro?.toLocaleString('pt-PT')}€
              </strong>
            </div>
            <div style={{ fontSize: 13, color: 'var(--ifm-color-emphasis-600)', marginTop: 8, borderTop: '1px solid var(--ifm-color-emphasis-300)', paddingTop: 8 }}>
              Lucro acumulado ({params.meses} meses): <strong style={{ color: (last?.acumLucro || 0) >= 0 ? '#16a34a' : '#dc2626' }}>{last?.acumLucro?.toLocaleString('pt-PT')}€</strong>
            </div>
          </div>
        </div>
      </div>

      <h3>Receita e Lucro Mensal</h3>
      <ResponsiveContainer width="100%" height={350}>
        <AreaChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="mes" fontSize={11} />
          <YAxis fontSize={11} />
          <Tooltip formatter={(v: number) => `${v}€`} />
          <Legend />
          <Area type="monotone" dataKey="receitaBruta" name="Receita bruta" stroke="#6366f1" fill="#6366f1" fillOpacity={0.1} />
          <Area type="monotone" dataKey="receitaLiquida" name="Receita liquida" stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.1} />
          <Area type="monotone" dataKey="lucro" name="Lucro" stroke="#16a34a" fill="#16a34a" fillOpacity={0.15} />
          <Line type="monotone" dataKey="custos" name="Custos fixos" stroke="#dc2626" strokeDasharray="5 5" />
        </AreaChart>
      </ResponsiveContainer>

      <h3 style={{ marginTop: 32 }}>Subscritores por Plano</h3>
      <ResponsiveContainer width="100%" height={300}>
        <BarChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="mes" fontSize={11} />
          <YAxis fontSize={11} />
          <Tooltip />
          <Legend />
          <Bar dataKey="paidPro" name="Pro" stackId="a" fill="#6366f1" />
          <Bar dataKey="paidEst" name="Estudante" stackId="a" fill="#f59e0b" />
          <Bar dataKey="paidEquipa" name="Equipa" stackId="a" fill="#06b6d4" />
        </BarChart>
      </ResponsiveContainer>

      <h3 style={{ marginTop: 32 }}>Free vs Pagantes</h3>
      <ResponsiveContainer width="100%" height={300}>
        <LineChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="mes" fontSize={11} />
          <YAxis fontSize={11} />
          <Tooltip />
          <Legend />
          <Line type="monotone" dataKey="freeUsers" name="Free users" stroke="#94a3b8" strokeWidth={2} />
          <Line type="monotone" dataKey="totalPaid" name="Pagantes" stroke="#16a34a" strokeWidth={2} />
        </LineChart>
      </ResponsiveContainer>

      <h3 style={{ marginTop: 32 }}>Acumulado</h3>
      <ResponsiveContainer width="100%" height={350}>
        <AreaChart data={data}>
          <CartesianGrid strokeDasharray="3 3" />
          <XAxis dataKey="mes" fontSize={11} />
          <YAxis fontSize={11} />
          <Tooltip formatter={(v: number) => `${v.toLocaleString('pt-PT')}€`} />
          <Legend />
          <Area type="monotone" dataKey="acumReceita" name="Receita bruta acum." stroke="#6366f1" fill="#6366f1" fillOpacity={0.08} />
          <Area type="monotone" dataKey="acumLiquida" name="Receita liquida acum." stroke="#8b5cf6" fill="#8b5cf6" fillOpacity={0.08} />
          <Area type="monotone" dataKey="acumLucro" name="Lucro acumulado" stroke="#16a34a" fill="#16a34a" fillOpacity={0.15} />
          <Line type="monotone" dataKey="acumCustos" name="Custos acum." stroke="#dc2626" strokeDasharray="5 5" />
        </AreaChart>
      </ResponsiveContainer>
    </div>
  );
}
