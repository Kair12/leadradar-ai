'use client';
import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Plus, Zap, ArrowRight, Trash2 } from 'lucide-react';
import { api, send } from '@/lib/api';
import type { Project } from '@/lib/types';
import type { Integration } from '@/features/integrations/integrations';
import { useApp } from '@/components/providers';
import { Heading, Loading, ErrorState, Modal, Badge } from '@/components/ui';
import { label } from '@/lib/labels';
type Rule = {
  id: string;
  project_id: string;
  name: string;
  is_active: boolean;
  min_lead_score: number;
  temperature: string | null;
  intent: string | null;
  action_type: string;
  action_config: { integration_id?: string };
};
export function Automations() {
  const { workspace, notify } = useApp(),
    qc = useQueryClient();
  const [modal, setModal] = useState(false),
    [name, setName] = useState('Горячие лиды в CRM'),
    [project, setProject] = useState(''),
    [score, setScore] = useState(80),
    [temperature, setTemperature] = useState('HOT'),
    [intent, setIntent] = useState(''),
    [integration, setIntegration] = useState(''),
    [busy, setBusy] = useState(false);
  const q = useQuery({
    queryKey: ['automations', workspace?.id],
    queryFn: () => api<Rule[]>('/automations?workspace_id=' + workspace!.id),
    enabled: !!workspace,
  });
  const ps = useQuery({
    queryKey: ['projects', workspace?.id],
    queryFn: () => api<Project[]>('/projects?workspace_id=' + workspace!.id),
    enabled: !!workspace,
  });
  const ins = useQuery({
    queryKey: ['integrations', workspace?.id],
    queryFn: () => api<Integration[]>('/integrations?workspace_id=' + workspace!.id),
    enabled: !!workspace,
  });
  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      const selected = ins.data?.find((i) => i.id === integration);
      await api(
        '/automations',
        send('POST', {
          name,
          project_id: project || ps.data?.[0]?.id,
          min_lead_score: score,
          temperature: temperature || null,
          intent: intent || null,
          action_type: selected?.type === 'WEBHOOK' ? 'WEBHOOK' : 'CREATE_CRM_LEAD',
          action_config: integration ? { integration_id: integration } : {},
        }),
      );
      setModal(false);
      qc.invalidateQueries({ queryKey: ['automations'] });
      notify('Правило создано. Оно применяется к новым найденным лидам.');
    } catch (e) {
      notify((e as Error).message, true);
    } finally {
      setBusy(false);
    }
  }
  async function change(id: string, method: string, data?: unknown) {
    try {
      await api('/automations/' + id, send(method, data));
      qc.invalidateQueries({ queryKey: ['automations'] });
      notify('Правило обновлено');
    } catch (e) {
      notify((e as Error).message, true);
    }
  }
  return (
    <>
      <Heading
        title="Автоматизации"
        subtitle="Сосредоточьтесь на клиентах. Рутинную передачу лидов возьмёт на себя радар."
        action={
          workspace?.role === 'OWNER' && (
            <button className="btn primary" onClick={() => setModal(true)}>
              <Plus size={17} />
              Создать правило
            </button>
          )
        }
      />
      <div className="automation-explainer">
        <div>
          <Zap size={24} />
          <strong>Правильный лид → правильное действие</strong>
          <p>Задайте условия — новые лиды будут автоматически попадать в CRM или webhook.</p>
        </div>
        <div className="rule-preview">
          <span>Score ≥ 80</span>
          <span>Горячий</span>
          <ArrowRight size={20} />
          <span className="green">Создать лид в CRM</span>
        </div>
      </div>
      {q.isLoading ? (
        <Loading />
      ) : q.error ? (
        <ErrorState error={q.error} />
      ) : !q.data?.length ? (
        <div className="card empty">
          <Zap size={32} />
          <h3>Пока нет правил</h3>
          <p>Создайте первое правило для автоматической передачи новых лидов.</p>
          {workspace?.role === 'OWNER' && (
            <button className="btn primary" onClick={() => setModal(true)}>
              Создать правило
            </button>
          )}
        </div>
      ) : (
        <div className="stack">
          {q.data.map((r) => (
            <section className="card rule-card" key={r.id}>
              <span className="rule-icon">
                <Zap size={21} />
              </span>
              <div className="rule-info">
                <h2>{r.name}</h2>
                <p>{ps.data?.find((p) => p.id === r.project_id)?.name}</p>
                <div className="rule-preview">
                  <span>Score ≥ {r.min_lead_score}</span>
                  {r.temperature && <Badge value={r.temperature} />}
                  {r.intent && <span>{label(r.intent)}</span>}
                  <ArrowRight size={16} />
                  <span>{r.action_type === 'WEBHOOK' ? 'Webhook' : 'Создать лид в CRM'}</span>
                </div>
              </div>
              {workspace?.role === 'OWNER' && (
                <>
                  <button
                    className={'toggle ' + (r.is_active ? 'on' : '')}
                    aria-label={r.is_active ? 'Приостановить правило' : 'Включить правило'}
                    aria-pressed={r.is_active}
                    onClick={() => change(r.id, 'PATCH', { is_active: !r.is_active })}
                  >
                    <i />
                  </button>
                  <button
                    className="icon-btn"
                    aria-label="Удалить правило"
                    onClick={() => change(r.id, 'DELETE')}
                  >
                    <Trash2 size={17} />
                  </button>
                </>
              )}
            </section>
          ))}
        </div>
      )}
      {modal && (
        <Modal title="Новое правило" onClose={() => setModal(false)}>
          <form onSubmit={save}>
            <label>
              Название
              <input
                required
                value={name}
                maxLength={200}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            <label>
              Проект
              <select
                required
                value={project || ps.data?.[0]?.id || ''}
                onChange={(e) => setProject(e.target.value)}
              >
                {!ps.data?.length && <option value="">Сначала создайте проект</option>}
                {ps.data?.map((p) => (
                  <option value={p.id} key={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </label>
            <div className="form-row">
              <label>
                Lead Score не ниже
                <input
                  type="number"
                  required
                  min={0}
                  max={100}
                  value={score}
                  onChange={(e) => setScore(Number(e.target.value))}
                />
              </label>
              <label>
                Температура
                <select value={temperature} onChange={(e) => setTemperature(e.target.value)}>
                  <option value="">Любая</option>
                  {['HOT', 'WARM', 'COLD'].map((v) => (
                    <option key={v} value={v}>
                      {label(v)}
                    </option>
                  ))}
                </select>
              </label>
            </div>
            <label>
              Намерение
              <select value={intent} onChange={(e) => setIntent(e.target.value)}>
                <option value="">Любое</option>
                {[
                  'BUYING_INTENT',
                  'SERVICE_SEARCH',
                  'PRODUCT_SEARCH',
                  'RECOMMENDATION_REQUEST',
                  'PRICE_INQUIRY',
                ].map((v) => (
                  <option value={v} key={v}>
                    {label(v)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              Действие
              <select value={integration} onChange={(e) => setIntegration(e.target.value)}>
                <option value="">CRM по умолчанию (без подключения — демо)</option>
                {ins.data?.map((i) => (
                  <option value={i.id} key={i.id}>
                    {i.type === 'WEBHOOK'
                      ? 'Webhook'
                      : i.provider === 'bitrix24'
                        ? 'Битрикс24'
                        : 'Демо CRM'}
                  </option>
                ))}
              </select>
            </label>
            <button className="btn primary" disabled={busy || !ps.data?.length}>
              {busy ? 'Сохранение…' : 'Создать правило'}
            </button>
          </form>
        </Modal>
      )}
    </>
  );
}
