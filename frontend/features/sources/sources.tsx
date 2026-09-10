'use client';
import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { useSearchParams } from 'next/navigation';
import {
  Plus,
  RefreshCw,
  Pause,
  Play,
  Trash2,
  Youtube,
  Radio,
  MessageSquare,
  Sparkles,
} from 'lucide-react';
import { api, send } from '@/lib/api';
import type { Source, Project, Page, Analysis } from '@/lib/types';
import { useApp } from '@/components/providers';
import { Heading, Loading, ErrorState, Empty, Badge, Modal } from '@/components/ui';
import { useJob } from '@/hooks/use-job';
import { date, label } from '@/lib/labels';
type Comment = {
  id: string;
  author_name: string;
  text: string;
  processing_status: string;
  analysis: (Analysis & { lead_score: number }) | null;
};
function SourceCard({
  source: s,
  onComments,
}: {
  source: Source;
  onComments: (id: string) => void;
}) {
  const { workspace, notify } = useApp();
  const qc = useQueryClient(),
    job = useJob();
  const [confirm, setConfirm] = useState(false);
  async function mutate(method: string, data?: unknown) {
    try {
      await api('/sources/' + s.id, send(method, data));
      qc.invalidateQueries({ queryKey: ['sources'] });
      notify(method === 'DELETE' ? 'Источник удалён' : 'Источник обновлён');
    } catch (e) {
      notify((e as Error).message, true);
    }
  }
  return (
    <section className="card source-card">
      <div className="section-head">
        <span className="source-logo large">
          {s.platform === 'YOUTUBE' ? <Youtube size={26} /> : <Radio size={25} />}
        </span>
        <Badge value={s.status} />
      </div>
      <div className="source-platform">
        {label(s.platform)}{' '}
        <span>
          {s.mode === 'connection_required'
            ? 'Требуется подключение'
            : s.mode === 'mock'
              ? 'Демо-данные'
              : 'API подключён'}
        </span>
      </div>
      <h2>{s.name}</h2>
      <p className="muted source-id">{s.external_id}</p>
      <div className="source-metrics">
        <div>
          <strong>{s.posts_count}</strong>
          <small>публикаций</small>
        </div>
        <div>
          <strong>{s.comments_count.toLocaleString('ru-RU')}</strong>
          <small>комментариев</small>
        </div>
      </div>
      <small className="muted">
        Последняя синхронизация: {s.last_synced_at ? date(s.last_synced_at) : 'ещё не запускалась'}
      </small>
      <div className="source-actions">
        {workspace?.role === 'OWNER' && (
          <>
            <button
              className="btn primary"
              disabled={job.busy || s.status === 'PAUSED' || s.mode === 'connection_required'}
              onClick={() => job.start('/sources/' + s.id + '/sync')}
            >
              <RefreshCw size={15} className={job.busy ? 'spin' : ''} />
              {job.busy ? 'Обработка…' : 'Синхронизировать'}
            </button>
            <button
              className="icon-btn"
              title={s.status === 'PAUSED' ? 'Возобновить' : 'Пауза'}
              onClick={() =>
                mutate('PATCH', { status: s.status === 'PAUSED' ? 'ACTIVE' : 'PAUSED' })
              }
            >
              {s.status === 'PAUSED' ? <Play size={17} /> : <Pause size={17} />}
            </button>
            <button className="icon-btn" title="Удалить источник" onClick={() => setConfirm(true)}>
              <Trash2 size={17} />
            </button>
          </>
        )}
      </div>
      <button className="text-link" onClick={() => onComments(s.project_id)}>
        <MessageSquare size={15} />
        Посмотреть комментарии
      </button>
      {confirm && (
        <Modal title="Удалить источник?" onClose={() => setConfirm(false)}>
          <p>Публикации, комментарии и связанные лиды будут удалены.</p>
          <button className="btn danger" onClick={() => mutate('DELETE')}>
            Удалить источник
          </button>
        </Modal>
      )}
    </section>
  );
}
export function Sources() {
  const { workspace, notify } = useApp();
  const params = useSearchParams(),
    qc = useQueryClient();
  const [modal, setModal] = useState(false),
    [saving, setSaving] = useState(false),
    [project, setProject] = useState(params.get('project') || ''),
    [name, setName] = useState(''),
    [platform, setPlatform] = useState('CUSTOM'),
    [externalId, setExternalId] = useState('demo'),
    [commentProject, setCommentProject] = useState('');
  const job = useJob();
  const q = useQuery({
    queryKey: ['sources', workspace?.id],
    queryFn: () => api<Source[]>('/sources?workspace_id=' + workspace!.id),
    enabled: !!workspace,
    refetchInterval: 15000,
  });
  const ps = useQuery({
    queryKey: ['projects', workspace?.id],
    queryFn: () => api<Project[]>('/projects?workspace_id=' + workspace!.id),
    enabled: !!workspace,
  });
  const comments = useQuery({
    queryKey: ['comments', commentProject],
    queryFn: () => api<Page<Comment>>('/projects/' + commentProject + '/comments?page_size=100'),
    enabled: !!commentProject,
  });
  const filtered = q.data?.filter(
    (s) => !params.get('project') || s.project_id === params.get('project'),
  );
  async function save(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    try {
      await api(
        '/projects/' + (project || ps.data?.[0]?.id) + '/sources',
        send('POST', { name, platform, external_id: externalId }),
      );
      setModal(false);
      qc.invalidateQueries({ queryKey: ['sources'] });
      notify('Источник добавлен');
    } catch (e) {
      notify((e as Error).message, true);
    } finally {
      setSaving(false);
    }
  }
  return (
    <>
      <Heading
        title="Источники"
        subtitle="Следите за разговорами там, где ваши клиенты ищут решения."
        action={
          workspace?.role === 'OWNER' && (
            <button className="btn primary" onClick={() => setModal(true)}>
              <Plus size={17} />
              Добавить источник
            </button>
          )
        }
      />
      <div className="info-box">
        <Radio size={18} />
        Синхронизация автоматически запускает анализ новых комментариев. Демо-источники явно
        отмечены на карточках.
      </div>
      {q.isLoading ? (
        <Loading />
      ) : q.error ? (
        <ErrorState error={q.error} />
      ) : filtered?.length ? (
        <div className="project-grid">
          {filtered.map((s) => (
            <SourceCard key={s.id} source={s} onComments={setCommentProject} />
          ))}
        </div>
      ) : (
        <Empty
          title="Подключите первый источник"
          text="Создайте проект, затем добавьте видео YouTube, канал или демонстрационный источник."
        />
      )}
      {modal && (
        <Modal title="Новый источник" onClose={() => setModal(false)}>
          {!ps.data?.length ? (
            <Empty title="Сначала создайте проект" />
          ) : (
            <form onSubmit={save}>
              <label>
                Проект
                <select
                  value={project || ps.data[0].id}
                  onChange={(e) => setProject(e.target.value)}
                >
                  {ps.data.map((p) => (
                    <option key={p.id} value={p.id}>
                      {p.name}
                    </option>
                  ))}
                </select>
              </label>
              <label>
                Название
                <input
                  required
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Название канала или обсуждения"
                  maxLength={200}
                />
              </label>
              <label>
                Платформа
                <select
                  value={platform}
                  onChange={(e) => {
                    setPlatform(e.target.value);
                    setExternalId(e.target.value === 'CUSTOM' ? 'demo' : '');
                  }}
                >
                  <option value="CUSTOM">Демонстрационный источник</option>
                  <option value="YOUTUBE">YouTube</option>
                  <option value="TELEGRAM_CHANNEL">Telegram — канал</option>
                  <option value="TELEGRAM_GROUP">Telegram — группа</option>
                  <option value="INSTAGRAM">Instagram — аккаунт</option>
                  <option value="TIKTOK">TikTok — аккаунт</option>
                </select>
              </label>
              <label>
                {['CUSTOM', 'YOUTUBE'].includes(platform) ? 'Внешний ID' : 'Ссылка или @username'}
                <input
                  required
                  value={externalId}
                  onChange={(e) => setExternalId(e.target.value)}
                  placeholder={
                    platform.startsWith('TELEGRAM')
                      ? 'https://t.me/channel или @channel'
                      : platform === 'INSTAGRAM'
                        ? 'https://instagram.com/account'
                        : platform === 'TIKTOK'
                          ? 'https://www.tiktok.com/@account'
                          : 'ID видео или канала UC…'
                  }
                />
              </label>
              {!['CUSTOM', 'YOUTUBE'].includes(platform) && (
                <p className="info-box">
                  Можно сохранить публичный канал, группу или аккаунт. Сбор сообщений и комментариев
                  станет доступен после подключения интеграции платформы.
                </p>
              )}
              <button className="btn primary" disabled={saving}>
                {saving ? 'Сохранение…' : 'Добавить источник'}
              </button>
            </form>
          )}
        </Modal>
      )}
      {commentProject && (
        <Modal title="Комментарии проекта" onClose={() => setCommentProject('')}>
          <div className="section-head">
            <p className="muted">Последние 100 комментариев</p>
            {workspace?.role === 'OWNER' && (
              <button
                className="btn"
                disabled={job.busy}
                onClick={() => job.start('/projects/' + commentProject + '/analyze')}
              >
                <Sparkles size={15} />
                Повторить неудавшийся анализ
              </button>
            )}
          </div>
          {comments.isLoading ? (
            <Loading />
          ) : comments.error ? (
            <ErrorState error={comments.error} />
          ) : (
            comments.data?.items.map((c) => (
              <div className="comment-row" key={c.id}>
                <strong>{c.author_name}</strong>
                <span className="badge">{label(c.processing_status)}</span>
                <p>{c.text}</p>
                {c.analysis && (
                  <small>
                    {label(c.analysis.intent)} · Score {c.analysis.lead_score} · {c.analysis.reason}
                  </small>
                )}
              </div>
            ))
          )}
        </Modal>
      )}
    </>
  );
}
