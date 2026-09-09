'use client';
import { useState } from 'react';
import Link from 'next/link';
import { useQuery } from '@tanstack/react-query';
import {
  Flame,
  Sun,
  UsersRound,
  MessageSquare,
  Plus,
  ArrowUpRight,
  Radio,
  Sparkles,
  ChevronRight,
  CalendarDays,
  ArrowRight,
} from 'lucide-react';
import { api } from '@/lib/api';
import type { Lead } from '@/lib/types';
import { useApp } from '@/components/providers';
import { Heading, Loading, ErrorState, Empty } from '@/components/ui';
import { LeadTable } from '@/features/leads/table';
import { label } from '@/lib/labels';
type Dashboard = {
  total_comments: number;
  processed_comments: number;
  total_leads: number;
  hot_leads: number;
  warm_leads: number;
  cold_leads: number;
  average_score: number;
  lead_rate: number;
  by_date: { date: string; total: number; hot: number }[];
  by_source: { name: string; count: number }[];
  by_intent: { name: string; count: number }[];
  recent_hot_leads: Lead[];
  active_sources: number;
  failed_comments: number;
};
function Chart({ data }: { data: Dashboard['by_date'] }) {
  const [hover, setHover] = useState<number | null>(null);
  const w = 740,
    h = 190,
    p = 28,
    max = Math.max(4, ...data.map((d) => d.total));
  const xy = (i: number, v: number) => [
    p + (i * (w - p * 2)) / (data.length - 1),
    h - p - (v * (h - p * 2)) / max,
  ];
  const line = (key: 'total' | 'hot') =>
    data.map((d, i) => `${i ? 'L' : 'M'}${xy(i, d[key]).join(',')}`).join(' ');
  return (
    <div className="chart">
      <svg
        viewBox={`0 0 ${w} ${h}`}
        role="img"
        aria-label="Количество новых и горячих лидов по дням"
      >
        <defs>
          <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
            <stop stopColor="#15947b" stopOpacity=".17" />
            <stop offset="1" stopColor="#15947b" stopOpacity="0" />
          </linearGradient>
        </defs>
        {[0, 1, 2, 3, 4].map((v) => (
          <g key={v}>
            <line
              x1={p}
              x2={w - p}
              y1={h - p - (v * (h - p * 2)) / 4}
              y2={h - p - (v * (h - p * 2)) / 4}
              stroke="#e9eeed"
              strokeDasharray="3 4"
            />
            <text x={2} y={h - p - (v * (h - p * 2)) / 4 + 4} fill="#91a19d" fontSize="10">
              {Math.round((v * max) / 4)}
            </text>
          </g>
        ))}
        <path d={`${line('total')} L${w - p},${h - p} L${p},${h - p} Z`} fill="url(#area)" />
        <path
          d={line('total')}
          fill="none"
          stroke="#188d75"
          strokeWidth="2.5"
          strokeLinejoin="round"
        />
        <path d={line('hot')} fill="none" stroke="#f0ac67" strokeWidth="2" strokeDasharray="5 4" />
        {data.map((d, i) => (
          <g key={d.date} onMouseEnter={() => setHover(i)} onMouseLeave={() => setHover(null)}>
            <rect x={xy(i, 0)[0] - 15} y="0" width="30" height={h} fill="transparent">
              <title>
                {d.date}: {d.total} лидов, {d.hot} горячих
              </title>
            </rect>
            {(i % Math.ceil(data.length / 7) === 0 || i === data.length - 1) && (
              <text x={xy(i, 0)[0]} y={h - 3} textAnchor="middle" fill="#91a19d" fontSize="10">
                {new Date(d.date).toLocaleDateString('ru-RU', { day: 'numeric', month: 'short' })}
              </text>
            )}
            {hover === i && (
              <circle
                cx={xy(i, d.total)[0]}
                cy={xy(i, d.total)[1]}
                r="5"
                fill="#188d75"
                stroke="white"
                strokeWidth="2"
              />
            )}
          </g>
        ))}
      </svg>
      <div className="chart-tooltip">
        {hover !== null
          ? `${data[hover].date} · ${data[hover].total} лидов · ${data[hover].hot} горячих`
          : 'Наведите на график, чтобы увидеть показатели дня'}
      </div>
    </div>
  );
}
export function Dashboard() {
  const { workspace, user } = useApp();
  const [days, setDays] = useState(14);
  const q = useQuery({
    queryKey: ['dashboard', workspace?.id, days],
    queryFn: () => api<Dashboard>('/dashboard?workspace_id=' + workspace!.id + '&days=' + days),
    enabled: !!workspace,
    refetchInterval: 30000,
  });
  if (!workspace)
    return (
      <>
        <Heading
          title="Добро пожаловать в LeadRadar"
          subtitle="Настройте первый проект — и начните находить клиентов."
        />
        <Empty title="Ваш радар готов к работе" />
      </>
    );
  if (q.isLoading) return <Loading />;
  if (q.error) return <ErrorState error={q.error} retry={() => q.refetch()} />;
  if (!q.data) return null;
  const d = q.data;
  const metrics = [
    {
      name: 'Горячие лиды',
      value: d.hot_leads,
      Icon: Flame,
      tone: 'hot',
      sub: 'Готовы к первому контакту',
      href: '/leads?temperature=HOT',
    },
    {
      name: 'Тёплые лиды',
      value: d.warm_leads,
      Icon: Sun,
      tone: 'warm',
      sub: 'Проявляют интерес к услугам',
      href: '/leads?temperature=WARM',
    },
    {
      name: 'Всего лидов',
      value: d.total_leads,
      Icon: UsersRound,
      tone: 'green',
      sub: `${d.lead_rate}% от обработанных комментариев`,
      href: '/leads',
    },
    {
      name: 'Комментариев изучено',
      value: d.processed_comments,
      Icon: MessageSquare,
      tone: 'blue',
      sub: `из ${d.total_comments} полученных`,
      href: '/sources',
    },
  ];
  return (
    <>
      <Heading
        title="Обзор"
        subtitle={`Всё, что нужно знать о ваших новых клиентах, ${user?.full_name.split(' ')[0]}.`}
        action={
          <div className="actions">
            <div className="date-select">
              <CalendarDays size={16} />
              <select
                aria-label="Период графика"
                value={days}
                onChange={(e) => setDays(Number(e.target.value))}
              >
                <option value={7}>Последние 7 дней</option>
                <option value={14}>Последние 14 дней</option>
                <option value={30}>Последние 30 дней</option>
              </select>
            </div>
            {workspace.role === 'OWNER' && (
              <Link className="btn primary" href="/projects/new">
                <Plus size={17} />
                Новый проект
              </Link>
            )}
          </div>
        }
      />
      <div className="insight-banner">
        <div className="insight-icon">
          <Sparkles size={22} />
        </div>
        <div>
          <strong>
            {d.hot_leads
              ? `${d.hot_leads} горячих лидов. Время начать разговор.`
              : 'Ваш следующий клиент уже задаёт вопросы.'}
          </strong>
          <p>
            {d.hot_leads
              ? 'Пользователи ищут ваши услуги. Откройте лиды и выберите, с кем связаться.'
              : 'Подключите источник и запустите поиск коммерческих намерений.'}
          </p>
        </div>
        <Link href={d.hot_leads ? '/leads?temperature=HOT' : '/sources'}>
          {d.hot_leads ? 'Посмотреть лиды' : 'К источникам'}
          <ArrowRight size={17} />
        </Link>
      </div>
      <div className="metric-grid">
        {metrics.map(({ name, value, Icon, tone, sub, href }) => (
          <Link href={href} key={name} className="metric-card card">
            <div className="metric-top">
              <span>{name}</span>
              <span className={'metric-icon ' + tone}>
                <Icon size={18} />
              </span>
            </div>
            <div className="metric-value">
              {value.toLocaleString('ru-RU')}
              <ArrowUpRight size={18} />
            </div>
            <p>{sub}</p>
          </Link>
        ))}
      </div>
      <div className="analytics-grid">
        <section className="card chart-card">
          <div className="section-head">
            <div>
              <h2>Динамика лидов</h2>
              <p>Новые возможности каждый день</p>
            </div>
            <div className="legend">
              <span>
                <i />
                Все лиды
              </span>
              <span>
                <i className="orange" />
                Горячие
              </span>
            </div>
          </div>
          <Chart data={d.by_date} />
        </section>
        <section className="card quality-card">
          <div className="section-head">
            <h2>Качество лидов</h2>
            <span className="muted">За всё время</span>
          </div>
          <div className="quality-visual">
            <div
              className="donut"
              style={{
                background: `conic-gradient(#218d75 0 ${(d.hot_leads / (d.total_leads || 1)) * 100}%, #efb574 0 ${((d.hot_leads + d.warm_leads) / (d.total_leads || 1)) * 100}%, #e4ebe8 0 100%)`,
              }}
            >
              <div>
                <strong>{d.total_leads}</strong>
                <span>всего лидов</span>
              </div>
            </div>
            <div className="quality-legend">
              {[
                ['Горячие', d.hot_leads, '#218d75'],
                ['Тёплые', d.warm_leads, '#efb574'],
                ['Холодные', d.cold_leads, '#dce5e1'],
              ].map(([n, v, c]) => (
                <div key={n}>
                  <i style={{ background: String(c) }} />
                  <span>{n}</span>
                  <b>{v}</b>
                </div>
              ))}
            </div>
          </div>
          <div className="quality-bottom">
            <Sparkles size={15} />
            <span>Средний Lead Score</span>
            <b>
              {d.average_score}
              <small>/100</small>
            </b>
          </div>
        </section>
      </div>
      <section className="card recent-card">
        <div className="section-head">
          <div>
            <h2>
              <Flame size={19} className="flame" />
              Последние горячие лиды<span className="count-badge">{d.hot_leads}</span>
            </h2>
            <p>Самые перспективные обсуждения для вашего бизнеса</p>
          </div>
          <Link className="text-link" href="/leads?temperature=HOT">
            Все горячие лиды
            <ArrowUpRight size={15} />
          </Link>
        </div>
        {d.recent_hot_leads.length ? (
          <LeadTable leads={d.recent_hot_leads} compact />
        ) : (
          <Empty
            title="Пока нет горячих лидов"
            text="Запустите источник и дождитесь анализа комментариев."
            href="/sources"
            action="К источникам"
          />
        )}
      </section>
      <div className="bottom-grid">
        <section className="card padded">
          <div className="section-head">
            <h2>
              <Radio size={18} />
              Ваши источники
            </h2>
            <Link className="text-link" href="/sources">
              Управлять
              <ChevronRight size={15} />
            </Link>
          </div>
          {d.by_source.length ? (
            d.by_source.map((s) => (
              <div className="source-stat" key={s.name}>
                <span className="source-logo">▶</span>
                <div>
                  <strong>{s.name}</strong>
                  <small>Найденные возможности</small>
                </div>
                <b>
                  {s.count}
                  <small> лидов</small>
                </b>
              </div>
            ))
          ) : (
            <p className="muted">Источники ещё не принесли лидов.</p>
          )}
          <div className="monitoring-status">
            <span className="live-dot" />
            {d.active_sources} активных источников
            {d.failed_comments > 0 && (
              <span className="field-error"> · Ошибок анализа: {d.failed_comments}</span>
            )}
          </div>
        </section>
        <section className="card padded">
          <h2>Что ищут ваши клиенты</h2>
          <p className="muted">Коммерческие намерения в найденных лидах</p>
          <div className="intent-bars">
            {d.by_intent.slice(0, 4).map((s) => (
              <div key={s.name}>
                <span>{label(s.name)}</span>
                <div>
                  <i style={{ width: `${(s.count / (d.total_leads || 1)) * 100}%` }} />
                </div>
                <b>{s.count}</b>
              </div>
            ))}
          </div>
        </section>
      </div>
    </>
  );
}
