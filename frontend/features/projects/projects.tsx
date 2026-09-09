'use client';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import { useState } from 'react';
import { Plus, ArrowUpRight, MapPin, Radio, FolderOpen, Pause, Play, Trash2 } from 'lucide-react';
import { api, send } from '@/lib/api';
import type { Project } from '@/lib/types';
import { useApp } from '@/components/providers';
import { Heading, Loading, ErrorState, Empty, Badge, Modal } from '@/components/ui';
export function Projects() {
  const { workspace } = useApp();
  const q = useQuery({
    queryKey: ['projects', workspace?.id],
    queryFn: () => api<Project[]>('/projects?workspace_id=' + workspace!.id),
    enabled: !!workspace,
  });
  return (
    <>
      <Heading
        title="Проекты"
        subtitle="У каждого бизнеса — свой радар возможностей."
        action={
          workspace?.role === 'OWNER' && (
            <Link className="btn primary" href="/projects/new">
              <Plus size={17} />
              Создать проект
            </Link>
          )
        }
      />
      {q.isLoading ? (
        <Loading />
      ) : q.error ? (
        <ErrorState error={q.error} />
      ) : !q.data?.length ? (
        <Empty />
      ) : (
        <div className="project-grid">
          {q.data.map((p) => (
            <Link className="project-card card" key={p.id} href={'/projects/' + p.id}>
              <div className="section-head">
                <span className="project-icon">
                  <FolderOpen size={23} />
                </span>
                <Badge value={p.status} />
              </div>
              <h2>{p.name}</h2>
              <p>{p.description || p.target_audience || 'Мониторинг потенциальных клиентов'}</p>
              <div className="tags">
                {p.services.slice(0, 3).map((s, i) => (
                  <span key={i}>{s.name}</span>
                ))}
              </div>
              <div className="project-foot">
                <span>
                  <MapPin size={14} />
                  {p.location || 'Любая география'}
                </span>
                <span>
                  <Radio size={14} />
                  {p.sources_count} источников
                </span>
                <ArrowUpRight size={18} />
              </div>
            </Link>
          ))}
        </div>
      )}
    </>
  );
}
export function ProjectDetail({ id }: { id: string }) {
  const { workspace, notify } = useApp();
  const qc = useQueryClient();
  const [confirm, setConfirm] = useState(false);
  const q = useQuery({ queryKey: ['project', id], queryFn: () => api<Project>('/projects/' + id) });
  const update = useMutation({
    mutationFn: (status: string) => api('/projects/' + id, send('PATCH', { status })),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['project', id] });
      notify('Проект обновлён');
    },
    onError: (e) => notify(e.message, true),
  });
  if (q.isLoading) return <Loading />;
  if (q.error) return <ErrorState error={q.error} />;
  if (!q.data) return null;
  const p = q.data;
  return (
    <>
      <Heading
        eyebrow="ПРОЕКТ / ОБЗОР"
        title={p.name}
        subtitle={p.description}
        action={<Badge value={p.status} />}
      />
      <div className="detail-grid">
        <section className="card padded">
          <h2>Профиль бизнеса</h2>
          <dl>
            <dt>Ниша</dt>
            <dd>{p.industry || 'Не указана'}</dd>
            <dt>География</dt>
            <dd>{p.location || 'Любая'}</dd>
            <dt>Идеальный клиент</dt>
            <dd>{p.target_audience || 'Не указан'}</dd>
          </dl>
          <h3>Услуги и продукты</h3>
          <div className="tags">
            {p.services.map((s, i) => (
              <span key={i}>{s.name}</span>
            ))}
          </div>
          <div className="actions">
            <Link className="btn primary" href={'/sources?project=' + id}>
              <Radio size={16} />
              Источники ({p.sources_count})
            </Link>
            <Link className="btn" href={'/leads?project=' + id}>
              Открыть лиды
            </Link>
          </div>
        </section>
        <section className="card padded">
          <h2>Управление проектом</h2>
          <p className="muted">Пауза останавливает новые синхронизации источников.</p>
          {workspace?.role === 'OWNER' && (
            <div className="stack">
              <Link className="btn" href={'/projects/new?edit=' + id}>
                Редактировать проект
              </Link>
              <button
                className="btn"
                disabled={update.isPending}
                onClick={() => update.mutate(p.status === 'ACTIVE' ? 'PAUSED' : 'ACTIVE')}
              >
                {p.status === 'ACTIVE' ? <Pause size={16} /> : <Play size={16} />}{' '}
                {p.status === 'ACTIVE' ? 'Приостановить' : 'Возобновить'}
              </button>
              <button className="btn danger" onClick={() => setConfirm(true)}>
                <Trash2 size={16} />
                Удалить проект
              </button>
            </div>
          )}
        </section>
      </div>
      {confirm && (
        <Modal title="Удалить проект?" onClose={() => setConfirm(false)}>
          <p>Источники, комментарии и лиды этого проекта будут удалены.</p>
          <button
            className="btn danger"
            onClick={async () => {
              try {
                await api('/projects/' + id, send('DELETE'));
                window.location.assign('/projects');
              } catch (e) {
                notify((e as Error).message, true);
              }
            }}
          >
            Удалить проект и данные
          </button>
        </Modal>
      )}
    </>
  );
}
