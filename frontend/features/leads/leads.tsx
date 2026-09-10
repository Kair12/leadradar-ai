'use client';
import { useState, useEffect } from 'react';
import { useQuery } from '@tanstack/react-query';
import { useSearchParams } from 'next/navigation';
import { Search, SlidersHorizontal, ChevronLeft, ChevronRight, X } from 'lucide-react';
import { api } from '@/lib/api';
import type { Lead, Page, Project } from '@/lib/types';
import { useApp } from '@/components/providers';
import { Heading, Loading, ErrorState, Empty } from '@/components/ui';
import { label } from '@/lib/labels';
import { LeadTable } from './table';
export function Leads() {
  const { workspace } = useApp(),
    params = useSearchParams();
  const [search, setSearch] = useState(''),
    [debounced, setDebounced] = useState(''),
    [temperature, setTemperature] = useState(params.get('temperature') || ''),
    [status, setStatus] = useState(''),
    [project, setProject] = useState(params.get('project') || ''),
    [page, setPage] = useState(1),
    [advanced, setAdvanced] = useState(false),
    [min, setMin] = useState(''),
    [max, setMax] = useState(''),
    [platform, setPlatform] = useState(''),
    [intent, setIntent] = useState(''),
    [location, setLocation] = useState(''),
    [from, setFrom] = useState(''),
    [to, setTo] = useState('');
  useEffect(() => {
    const t = setTimeout(() => setDebounced(search), 300);
    return () => clearTimeout(t);
  }, [search]);
  useEffect(
    () => setPage(1),
    [
      workspace?.id,
      debounced,
      temperature,
      status,
      project,
      min,
      max,
      platform,
      intent,
      location,
      from,
      to,
    ],
  );
  useEffect(() => setProject(params.get('project') || ''), [workspace?.id, params]);
  const ps = useQuery({
    queryKey: ['projects', workspace?.id],
    queryFn: () => api<Project[]>('/projects?workspace_id=' + workspace!.id),
    enabled: !!workspace,
  });
  const f = new URLSearchParams({
    workspace_id: workspace?.id || '',
    page: String(page),
    page_size: '10',
  });
  for (const [k, v] of Object.entries({
    search: debounced,
    temperature,
    status,
    project_id: project,
    min_score: min,
    max_score: max,
    platform,
    intent,
    location,
    date_from: from ? from + 'T00:00:00Z' : '',
    date_to: to ? to + 'T23:59:59.999Z' : '',
  })) {
    if (v) f.set(k, v);
  }
  const q = useQuery({
    queryKey: ['leads', f.toString()],
    queryFn: () => api<Page<Lead>>('/leads?' + f),
    enabled: !!workspace,
  });
  function reset() {
    setSearch('');
    setTemperature('');
    setStatus('');
    setProject('');
    setMin('');
    setMax('');
    setPlatform('');
    setIntent('');
    setLocation('');
    setFrom('');
    setTo('');
  }
  return (
    <>
      <Heading title="Лиды" subtitle="Люди, которым ваши услуги нужны прямо сейчас." />
      <div className="card">
        <div className="filter-bar">
          <div className="tabs">
            {[
              ['', 'Все лиды'],
              ['HOT', 'Горячие'],
              ['WARM', 'Тёплые'],
              ['COLD', 'Холодные'],
            ].map(([v, l]) => (
              <button
                className={temperature === v ? 'selected' : ''}
                key={v}
                onClick={() => setTemperature(v)}
              >
                {v === 'HOT' && <span className="hot-dot" />}
                {l}
                {!v && q.data && <small>{q.data.total}</small>}
              </button>
            ))}
          </div>
          <div className="filter-controls">
            <div className="search-input">
              <Search size={17} />
              <input
                aria-label="Поиск лидов"
                placeholder="Имя или комментарий"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
              />
            </div>
            <select
              aria-label="Проект"
              value={project}
              onChange={(e) => setProject(e.target.value)}
            >
              <option value="">Все проекты</option>
              {ps.data?.map((p) => (
                <option key={p.id} value={p.id}>
                  {p.name}
                </option>
              ))}
            </select>
            <select aria-label="Статус" value={status} onChange={(e) => setStatus(e.target.value)}>
              <option value="">Все статусы</option>
              {['NEW', 'REVIEWED', 'CONTACTED', 'QUALIFIED', 'WON', 'LOST', 'IGNORED'].map((v) => (
                <option key={v} value={v}>
                  {label(v)}
                </option>
              ))}
            </select>
            <button className="btn" onClick={() => setAdvanced(!advanced)}>
              <SlidersHorizontal size={16} />
              Фильтры
            </button>
          </div>
        </div>
        {advanced && (
          <div className="advanced-filters">
            <label>
              Score от
              <input
                type="number"
                min="0"
                max="100"
                value={min}
                onChange={(e) => setMin(e.target.value)}
              />
            </label>
            <label>
              Score до
              <input
                type="number"
                min="0"
                max="100"
                value={max}
                onChange={(e) => setMax(e.target.value)}
              />
            </label>
            <label>
              Платформа
              <select value={platform} onChange={(e) => setPlatform(e.target.value)}>
                <option value="">Все</option>
                <option value="CUSTOM">Демо</option>
                <option value="YOUTUBE">YouTube</option>
                <option value="TELEGRAM_CHANNEL">Telegram — канал</option>
                <option value="TELEGRAM_GROUP">Telegram — группа</option>
                <option value="INSTAGRAM">Instagram — аккаунт</option>
                <option value="TIKTOK">TikTok — аккаунт</option>
              </select>
            </label>
            <label>
              Намерение
              <select value={intent} onChange={(e) => setIntent(e.target.value)}>
                <option value="">Все</option>
                {[
                  'SERVICE_SEARCH',
                  'PRODUCT_SEARCH',
                  'PRICE_INQUIRY',
                  'RECOMMENDATION_REQUEST',
                  'BUYING_INTENT',
                ].map((v) => (
                  <option value={v} key={v}>
                    {label(v)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Город
              <input value={location} onChange={(e) => setLocation(e.target.value)} />
            </label>
            <label>
              С даты
              <input type="date" value={from} onChange={(e) => setFrom(e.target.value)} />
            </label>
            <label>
              По дату
              <input type="date" value={to} onChange={(e) => setTo(e.target.value)} />
            </label>
            <button className="btn" onClick={reset}>
              <X size={15} />
              Сбросить
            </button>
          </div>
        )}
        {q.isLoading ? (
          <Loading />
        ) : q.error ? (
          <ErrorState error={q.error} retry={() => q.refetch()} />
        ) : q.data?.items.length ? (
          <>
            <LeadTable leads={q.data.items} />
            <div className="pagination">
              <span>
                Показано {(page - 1) * 10 + 1}–{Math.min(page * 10, q.data.total)} из {q.data.total}{' '}
                лидов
              </span>
              <div>
                <button
                  className="icon-btn"
                  aria-label="Предыдущая страница"
                  disabled={page === 1}
                  onClick={() => setPage(page - 1)}
                >
                  <ChevronLeft size={18} />
                </button>
                <b>{page}</b>
                <button
                  className="icon-btn"
                  aria-label="Следующая страница"
                  disabled={page * 10 >= q.data.total}
                  onClick={() => setPage(page + 1)}
                >
                  <ChevronRight size={18} />
                </button>
              </div>
            </div>
          </>
        ) : (
          <Empty
            title="Лиды не найдены"
            text="Измените фильтры или запустите синхронизацию подключённого источника."
            href="/sources"
            action="Открыть источники"
          />
        )}
      </div>
    </>
  );
}
