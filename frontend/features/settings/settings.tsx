'use client';
import { useState, useEffect } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { Building2, UsersRound, Plus, Save, ShieldCheck } from 'lucide-react';
import { api, send } from '@/lib/api';
import { useApp } from '@/components/providers';
import { Heading, Modal } from '@/components/ui';
export function Settings() {
  const { workspace, user, notify, selectWorkspace } = useApp(),
    qc = useQueryClient();
  const [name, setName] = useState(workspace?.name || ''),
    [email, setEmail] = useState(''),
    [modal, setModal] = useState(false),
    [newName, setNewName] = useState(''),
    [busy, setBusy] = useState(false);
  useEffect(() => setName(workspace?.name || ''), [workspace]);
  const members = useQuery({
    queryKey: ['members', workspace?.id],
    queryFn: () =>
      api<{ id: string; full_name: string; email: string; role: string }[]>(
        '/workspaces/' + workspace!.id + '/members',
      ),
    enabled: !!workspace,
  });
  async function act(path: string, method: string, data: unknown, message: string) {
    setBusy(true);
    try {
      const result = await api<{ id: string }>(path, send(method, data));
      qc.invalidateQueries();
      notify(message);
      return result;
    } catch (e) {
      notify((e as Error).message, true);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <Heading
        title="Настройки"
        subtitle="Рабочие пространства, команда и ваш аккаунт."
        action={
          <button className="btn primary" onClick={() => setModal(true)}>
            <Plus size={17} />
            Новый Workspace
          </button>
        }
      />
      <div className="settings-grid">
        <section className="card padded">
          <h2>
            <Building2 size={19} />
            Рабочее пространство
          </h2>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              act('/workspaces/' + workspace?.id, 'PATCH', { name }, 'Название сохранено');
            }}
          >
            <label>
              Название
              <input
                value={name}
                required
                maxLength={200}
                disabled={workspace?.role !== 'OWNER'}
                onChange={(e) => setName(e.target.value)}
              />
            </label>
            {workspace?.role === 'OWNER' && (
              <button className="btn" disabled={busy}>
                <Save size={16} />
                Сохранить
              </button>
            )}
          </form>
          <div className="info-box">
            <ShieldCheck size={18} />
            Данные каждого Workspace изолированы. Проекты видны только участникам.
          </div>
        </section>
        <section className="card padded">
          <h2>Ваш аккаунт</h2>
          <dl>
            <dt>Имя</dt>
            <dd>{user?.full_name}</dd>
            <dt>Email</dt>
            <dd>{user?.email}</dd>
            <dt>Язык интерфейса</dt>
            <dd>Русский</dd>
          </dl>
          <p className="muted">Казахский и английский запланированы для следующих версий.</p>
        </section>
        <section className="card padded team-card">
          <h2>
            <UsersRound size={19} />
            Команда
          </h2>
          {members.error && <p className="field-error">{members.error.message}</p>}
          {members.data?.map((m) => (
            <div className="member-row" key={m.id}>
              <span className="avatar">{m.full_name[0]}</span>
              <div>
                <strong>{m.full_name}</strong>
                <small>{m.email}</small>
              </div>
              <span className="badge">{m.role === 'OWNER' ? 'Владелец' : 'Участник'}</span>
            </div>
          ))}
          {workspace?.role === 'OWNER' && (
            <form
              className="inline-form"
              onSubmit={(e) => {
                e.preventDefault();
                act(
                  '/workspaces/' + workspace.id + '/members',
                  'POST',
                  { email },
                  'Участник добавлен',
                );
              }}
            >
              <input
                type="email"
                required
                aria-label="Email нового участника"
                placeholder="Email зарегистрированного пользователя"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
              <button className="btn" disabled={busy}>
                Добавить участника
              </button>
            </form>
          )}
          <p className="muted">
            Участники работают с лидами. Проекты и интеграции настраивает владелец.
          </p>
        </section>
      </div>
      {modal && (
        <Modal title="Новое рабочее пространство" onClose={() => setModal(false)}>
          <form
            onSubmit={async (e) => {
              e.preventDefault();
              const w = await act('/workspaces', 'POST', { name: newName }, 'Workspace создан');
              if (w) {
                selectWorkspace(w.id);
                setModal(false);
              }
            }}
          >
            <label>
              Название компании
              <input
                required
                maxLength={200}
                value={newName}
                onChange={(e) => setNewName(e.target.value)}
                placeholder="Название компании"
              />
            </label>
            <button className="btn primary" disabled={busy}>
              Создать Workspace
            </button>
          </form>
        </Modal>
      )}
    </>
  );
}
