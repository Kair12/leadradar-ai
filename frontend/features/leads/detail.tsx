'use client';
import { useState, useEffect } from 'react';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import Link from 'next/link';
import {
  ArrowLeft,
  Sparkles,
  Send,
  CheckCircle2,
  MessageSquare,
  Save,
  UserRound,
} from 'lucide-react';
import { api, send } from '@/lib/api';
import type { Lead } from '@/lib/types';
import { useApp } from '@/components/providers';
import { Heading, Badge, Score, Loading, ErrorState, External } from '@/components/ui';
import { label, date } from '@/lib/labels';
import { useJob } from '@/hooks/use-job';
export function LeadDetail({ id }: { id: string }) {
  const { notify, workspace } = useApp();
  const qc = useQueryClient(),
    job = useJob();
  const [notes, setNotes] = useState('');
  const q = useQuery({ queryKey: ['lead', id], queryFn: () => api<Lead>('/leads/' + id) });
  const members = useQuery({
    queryKey: ['members', workspace?.id],
    queryFn: () =>
      api<{ user_id: string; full_name: string }[]>('/workspaces/' + workspace!.id + '/members'),
    enabled: !!workspace,
  });
  useEffect(() => {
    if (q.data) setNotes(q.data.notes);
  }, [q.data]);
  const change = useMutation({
    mutationFn: (data: unknown) => api('/leads/' + id, send('PATCH', data)),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['lead', id] });
      notify('Лид обновлён');
    },
    onError: (e) => notify(e.message, true),
  });
  if (q.isLoading) return <Loading />;
  if (q.error) return <ErrorState error={q.error} />;
  if (!q.data) return null;
  const l = q.data,
    a = l.analysis;
  return (
    <>
      <Link href="/leads" className="back-link">
        <ArrowLeft size={16} />
        Все лиды
      </Link>
      <Heading
        eyebrow={l.project_name}
        title={l.comment.author_name || 'Потенциальный клиент'}
        subtitle={
          '@' +
          l.comment.author_username +
          ' · ' +
          label(l.source.platform) +
          ' · ' +
          date(l.created_at)
        }
        action={
          <div className="actions">
            {l.comment.url ? (
              <External href={l.comment.url}>Открыть комментарий / сообщение</External>
            ) : (
              <span className="muted">Ссылка на оригинал отсутствует · демо или старые данные</span>
            )}
            <button
              className="btn primary"
              disabled={job.busy || !!l.crm_external_id}
              onClick={() => job.start('/leads/' + id + '/send-to-crm')}
            >
              {l.crm_external_id ? <CheckCircle2 size={17} /> : <Send size={17} />}{' '}
              {l.crm_external_id ? 'Передан в CRM' : job.busy ? 'Передача…' : 'Отправить в CRM'}
            </button>
          </div>
        }
      />
      <div className="detail-grid">
        <div className="stack">
          <section className="card padded">
            <div className="section-head">
              <h2>
                <MessageSquare size={18} />
                Исходный комментарий
              </h2>
              <span className="muted">{label(l.source.platform)}</span>
            </div>
            <blockquote>{l.comment.text}</blockquote>
            {l.comment.url && (
              <External href={l.comment.url}>Перейти к исходному комментарию / сообщению</External>
            )}
            <div className="comment-context">
              <div className="avatar">{l.comment.author_name.slice(0, 2)}</div>
              <div>
                <strong>{l.comment.author_name}</strong>
                <External href={l.comment.author_profile_url}>Публичный профиль</External>
              </div>
            </div>
            <div className="post-context">
              <small>ПОД ПУБЛИКАЦИЕЙ</small>
              <p>{l.post.title}</p>
              <External href={l.post.url}>Оригинальная публикация</External>
            </div>
          </section>
          <section className="card padded ai-analysis">
            <div className="section-head">
              <h2>
                <Sparkles size={19} />
                AI-анализ
              </h2>
              <span className="model-label">{a.model_name}</span>
            </div>
            <div className="ai-reason">{a.reason}</div>
            <div className="analysis-grid">
              {[
                ['Намерение', label(a.intent)],
                ['Уверенность', Math.round(a.intent_confidence * 100) + '%'],
                ['Услуга / продукт', a.product || 'Не указано'],
                ['География', a.location || 'Не указана'],
                ['Бюджет', a.budget_text || 'Не указан'],
                ['Срочность', label(a.urgency)],
              ].map(([k, v]) => (
                <div key={k}>
                  <small>{k}</small>
                  <strong>{v}</strong>
                </div>
              ))}
            </div>
          </section>
          <section className="card padded">
            <h2>Заметки</h2>
            <textarea
              aria-label="Заметка к лиду"
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              rows={4}
              maxLength={10000}
              placeholder="Добавьте контекст для вашей команды…"
            />
            <button
              className="btn"
              disabled={change.isPending}
              onClick={() => change.mutate({ notes })}
            >
              <Save size={16} />
              Сохранить заметку
            </button>
          </section>
        </div>
        <aside className="stack">
          <section className="card padded lead-score-card">
            <div className="eyebrow">ПОТЕНЦИАЛ ЛИДА</div>
            <div className="big-score">
              {l.lead_score}
              <span>/100</span>
            </div>
            <Score value={l.lead_score} />
            <Badge value={l.temperature} />
            <p>Оценка на основе намерения, соответствия услугам, географии и срочности.</p>
          </section>
          <section className="card padded">
            <h2>Работа с лидом</h2>
            <label>
              Статус
              <select
                value={l.status}
                disabled={change.isPending}
                onChange={(e) => change.mutate({ status: e.target.value })}
              >
                {['NEW', 'REVIEWED', 'CONTACTED', 'QUALIFIED', 'WON', 'LOST', 'IGNORED'].map(
                  (v) => (
                    <option value={v} key={v}>
                      {label(v)}
                    </option>
                  ),
                )}
              </select>
            </label>
            <label>
              Ответственный
              <select
                value={l.assigned_to || ''}
                disabled={change.isPending}
                onChange={(e) => change.mutate({ assigned_to: e.target.value || null })}
              >
                <option value="">Не назначен</option>
                {members.data?.map((m) => (
                  <option key={m.user_id} value={m.user_id}>
                    {m.full_name}
                  </option>
                ))}
              </select>
            </label>
            <button
              className="btn text-danger"
              disabled={change.isPending}
              onClick={() => change.mutate({ status: 'IGNORED' })}
            >
              Не подходит
            </button>
            {l.crm_external_id && (
              <div className="info-box">
                <CheckCircle2 size={17} />{' '}
                {l.crm_provider === 'mock' ? 'Демонстрационная CRM' : 'Bitrix24'}
                <br />
                <small>{l.crm_external_id}</small>
              </div>
            )}
          </section>
        </aside>
      </div>
    </>
  );
}
