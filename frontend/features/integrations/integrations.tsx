'use client';
import { useState } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Plug, Check, LockKeyhole, Youtube, Sparkles, ArrowUpRight } from 'lucide-react';
import { api, send } from '@/lib/api';
import { useApp } from '@/components/providers';
import { Heading, Loading, ErrorState, Modal } from '@/components/ui';
export type Integration = { id: string; provider: string; type: string; is_active: boolean };
type Providers = {
  ai: { provider: string; model: string };
  youtube: { configured: boolean };
  crm_default: string;
};
export function Integrations() {
  const { workspace, notify } = useApp(),
    qc = useQueryClient();
  const [provider, setProvider] = useState(''),
    [url, setUrl] = useState(''),
    [busy, setBusy] = useState(false);
  const q = useQuery({
    queryKey: ['integrations', workspace?.id],
    queryFn: () => api<Integration[]>('/integrations?workspace_id=' + workspace!.id),
    enabled: !!workspace,
  });
  const providers = useQuery({
    queryKey: ['providers'],
    queryFn: () => api<Providers>('/providers'),
  });
  async function connect(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    try {
      await api(
        '/integrations',
        send('POST', {
          workspace_id: workspace!.id,
          provider,
          type: provider === 'webhook' ? 'WEBHOOK' : 'CRM',
          credentials:
            provider === 'mock' ? {} : provider === 'webhook' ? { url } : { webhook_url: url },
        }),
      );
      qc.invalidateQueries({ queryKey: ['integrations'] });
      setProvider('');
      setUrl('');
      notify('Интеграция подключена');
    } catch (e) {
      notify((e as Error).message, true);
    } finally {
      setBusy(false);
    }
  }
  async function disconnect(id: string) {
    try {
      await api('/integrations/' + id, send('DELETE'));
      qc.invalidateQueries({ queryKey: ['integrations'] });
      notify('Интеграция отключена');
    } catch (e) {
      notify((e as Error).message, true);
    }
  }
  return (
    <>
      <Heading
        title="Интеграции"
        subtitle="Соедините поиск клиентов с привычными инструментами команды."
      />
      <div className="section-label">
        CRM <span>Передавайте лиды вместе с контекстом и AI-анализом</span>
      </div>
      {q.isLoading ? (
        <Loading />
      ) : q.error ? (
        <ErrorState error={q.error} />
      ) : (
        <div className="integration-grid">
          {[
            {
              id: 'bitrix24',
              name: 'Битрикс24',
              logo: '24',
              color: 'bitrix',
              text: 'Лиды из обсуждений прямо в вашу CRM.',
            },
            {
              id: 'mock',
              name: 'Демо CRM',
              logo: '↗',
              color: 'mock',
              text: 'Проверьте полный сценарий без API-ключей.',
            },
            {
              id: 'amocrm',
              name: 'amoCRM',
              logo: 'amo',
              color: 'amo',
              text: 'Управление продажами и сделками.',
            },
            {
              id: 'hubspot',
              name: 'HubSpot',
              logo: 'H',
              color: 'hubspot',
              text: 'Единое пространство для команды продаж.',
            },
          ].map((p) => {
            const connected = q.data?.find((i) => i.provider === p.id && i.is_active),
              soon = ['amocrm', 'hubspot'].includes(p.id);
            return (
              <section className="card integration-card" key={p.id}>
                <div className="section-head">
                  <span className={'integration-logo ' + p.color}>{p.logo}</span>
                  {connected && (
                    <span className="badge active">
                      <Check size={12} />
                      Подключено
                    </span>
                  )}
                </div>
                <h2>{p.name}</h2>
                <p>{p.text}</p>
                {soon ? (
                  <span className="coming-soon">Скоро</span>
                ) : workspace?.role === 'OWNER' ? (
                  <button
                    className="btn"
                    onClick={() => (connected ? disconnect(connected.id) : setProvider(p.id))}
                  >
                    {connected ? 'Отключить' : 'Подключить'}
                    <Plug size={15} />
                  </button>
                ) : (
                  <span className="muted">Настраивает владелец</span>
                )}
              </section>
            );
          })}
        </div>
      )}
      <div className="section-label">
        Источники и AI <span>Настраиваются переменными окружения на сервере</span>
      </div>
      <div className="integration-grid">
        <section className="card integration-card">
          <span className="integration-logo youtube">
            <Youtube />
          </span>
          <h2>YouTube</h2>
          <p>
            {providers.data?.youtube.configured
              ? 'API-ключ подключён. Доступны видео и каналы.'
              : 'API-ключ не задан. YouTube работает на демонстрационных комментариях.'}
          </p>
          <span className="badge">
            {providers.data?.youtube.configured ? 'API подключён' : 'Демо-режим'}
          </span>
        </section>
        <section className="card integration-card">
          <span className="integration-logo mock">
            <Sparkles />
          </span>
          <h2>AI Provider</h2>
          <p>
            {providers.data?.ai.provider === 'mock'
              ? 'Демонстрационный анализ по правилам. Для LLM задайте AI_PROVIDER=llm и ключ на сервере.'
              : 'Подключён LLM API с проверкой структурированных ответов.'}
          </p>
          <span className="model-label">{providers.data?.ai.model || 'Загрузка…'}</span>
        </section>
        <section className="card integration-card">
          <span className="integration-logo amo">
            <ArrowUpRight />
          </span>
          <h2>Webhook</h2>
          <p>Передавайте лиды в сервис на разрешённом администратором HTTPS-хосте.</p>
          {workspace?.role === 'OWNER' && (
            <button className="btn" onClick={() => setProvider('webhook')}>
              Настроить
            </button>
          )}
        </section>
      </div>
      <div className="security-note">
        <LockKeyhole size={17} />
        Ключи шифруются на сервере и не возвращаются в браузер.
      </div>
      {provider && (
        <Modal
          title={
            provider === 'mock'
              ? 'Подключить демонстрационную CRM'
              : provider === 'webhook'
                ? 'Подключить webhook'
                : 'Подключить Битрикс24'
          }
          onClose={() => {
            setProvider('');
            setUrl('');
          }}
        >
          <form onSubmit={connect}>
            {provider !== 'mock' && (
              <>
                <label>
                  {provider === 'webhook' ? 'HTTPS URL' : 'Входящий webhook Bitrix24'}
                  <input
                    type="password"
                    autoComplete="off"
                    required
                    value={url}
                    onChange={(e) => setUrl(e.target.value)}
                    placeholder="https://company.bitrix24.kz/rest/…"
                  />
                </label>
                <p className="muted">
                  {provider === 'webhook'
                    ? 'Хост должен быть добавлен в WEBHOOK_ALLOWED_HOSTS на сервере.'
                    : 'Создайте входящий webhook с правами CRM. Перед сохранением приложение проверит доступ.'}
                </p>
              </>
            )}
            {provider === 'mock' && (
              <p>
                Демонстрационная CRM присваивает лиду внешний ID. Никакие данные не отправляются во
                внешние сервисы.
              </p>
            )}
            <button className="btn primary" disabled={busy}>
              {busy ? 'Проверка подключения…' : 'Подключить'}
            </button>
          </form>
        </Modal>
      )}
    </>
  );
}
