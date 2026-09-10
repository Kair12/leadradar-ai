'use client';
import { useState, useEffect } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { useRouter, useSearchParams } from 'next/navigation';
import { useQueryClient } from '@tanstack/react-query';
import { Check, ArrowLeft, ArrowRight, Plus, X, Radio } from 'lucide-react';
import { api, send } from '@/lib/api';
import { useApp } from '@/components/providers';
import { Heading, Submit } from '@/components/ui';
import type { Project, Workspace } from '@/lib/types';
const schema = z.object({
  name: z.string().min(1, 'Укажите название').max(200),
  industry: z.string(),
  location: z.string(),
  description: z.string(),
  target_audience: z.string(),
});
export function Wizard() {
  const { workspace, notify } = useApp();
  const router = useRouter(),
    params = useSearchParams(),
    qc = useQueryClient();
  const edit = params.get('edit');
  const [step, setStep] = useState(0),
    [services, setServices] = useState<string[]>([]),
    [service, setService] = useState(''),
    [workspaceName, setWorkspaceName] = useState('Моя компания'),
    [sourceName, setSourceName] = useState('Демонстрационный источник'),
    [sourceId, setSourceId] = useState('demo'),
    [platform, setPlatform] = useState('CUSTOM');
  const {
    register,
    handleSubmit,
    trigger,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
    defaultValues: { name: '', industry: '', location: '', description: '', target_audience: '' },
  });
  useEffect(() => {
    if (edit)
      api<Project>('/projects/' + edit)
        .then((p) => {
          reset(p);
          setServices(p.services.map((s) => s.name));
        })
        .catch((e) => notify(e.message, true));
  }, [edit, reset, notify]);
  async function submit(data: z.infer<typeof schema>) {
    try {
      let wid = workspace?.id;
      if (!wid) {
        const w = await api<Workspace>('/workspaces', send('POST', { name: workspaceName }));
        wid = w.id;
      }
      const payload = { ...data, services: services.map((name) => ({ name, keywords: [name] })) };
      const p = await api<Project>(
        edit ? '/projects/' + edit : '/projects',
        send(edit ? 'PATCH' : 'POST', edit ? payload : { ...payload, workspace_id: wid }),
      );
      if (!edit && sourceId.trim()) {
        try {
          await api(
            '/projects/' + p.id + '/sources',
            send('POST', { name: sourceName, external_id: sourceId, platform }),
          );
        } catch (e) {
          notify('Проект создан, источник не добавлен: ' + (e as Error).message, true);
          router.push('/projects/' + p.id);
          return;
        }
      }
      await qc.invalidateQueries();
      notify(edit ? 'Проект обновлён' : 'Проект создан. Запустите синхронизацию источника.');
      router.push('/projects/' + p.id);
    } catch (e) {
      notify((e as Error).message, true);
    }
  }
  const steps = ['О бизнесе', 'Услуги', 'Аудитория', 'Источник'];
  return (
    <>
      <Heading
        eyebrow="НОВАЯ ВОЗМОЖНОСТЬ"
        title={edit ? 'Настройки проекта' : 'Настройте свой радар'}
        subtitle="Чем лучше мы знаем ваш бизнес, тем точнее находим клиентов."
      />
      <div className="wizard-layout">
        <aside className="wizard-steps">
          {steps.map((s, i) => (
            <div className={step === i ? 'current' : step > i ? 'done' : ''} key={s}>
              <span>{step > i ? <Check size={16} /> : String(i + 1).padStart(2, '0')}</span>
              <div>
                <strong>{s}</strong>
                <small>
                  {
                    [
                      'Название, ниша и география',
                      'Что вы предлагаете',
                      'Кого вы хотите найти',
                      'Где искать клиентов',
                    ][i]
                  }
                </small>
              </div>
            </div>
          ))}
          <div className="wizard-tip">
            <Radio size={24} />
            <p>
              Начните с одной ниши и одного источника. Радар поможет увидеть, какие обсуждения
              приносят лиды.
            </p>
          </div>
        </aside>
        <form className="card wizard-form" onSubmit={handleSubmit(submit)}>
          <div className="eyebrow">ШАГ {step + 1} ИЗ 4</div>
          <h2>
            {
              [
                'Расскажите о вашем бизнесе',
                'Что вы продаёте?',
                'Кто ваш идеальный клиент?',
                'Подключите первый источник',
              ][step]
            }
          </h2>
          {step === 0 && (
            <>
              <label>
                Название проекта
                <input {...register('name')} placeholder="Ремонт квартир — Астана" />
                {errors.name && <small className="field-error">{errors.name.message}</small>}
              </label>
              {!workspace && (
                <label>
                  Название компании / Workspace
                  <input
                    value={workspaceName}
                    required
                    onChange={(e) => setWorkspaceName(e.target.value)}
                  />
                </label>
              )}
              <div className="form-row">
                <label>
                  Ниша
                  <input {...register('industry')} placeholder="Строительство и ремонт" />
                </label>
                <label>
                  География
                  <input {...register('location')} placeholder="Астана" />
                </label>
              </div>
              <label>
                О бизнесе
                <textarea {...register('description')} placeholder="Что отличает вашу компанию?" />
              </label>
            </>
          )}
          {step === 1 && (
            <>
              <p className="muted">
                Добавьте услуги или продукты. Они станут контекстом для AI-анализа.
              </p>
              <div className="inline-form">
                <input
                  aria-label="Услуга"
                  value={service}
                  onChange={(e) => setService(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === 'Enter') {
                      e.preventDefault();
                      if (service.trim()) {
                        setServices([...services, service.trim()]);
                        setService('');
                      }
                    }
                  }}
                  placeholder="Например, ремонт под ключ"
                />
                <button
                  type="button"
                  className="btn"
                  onClick={() => {
                    if (service.trim()) {
                      setServices([...services, service.trim()]);
                      setService('');
                    }
                  }}
                >
                  <Plus size={17} />
                  Добавить
                </button>
              </div>
              <div className="service-list">
                {services.map((s, i) => (
                  <div key={i}>
                    <Check size={17} />
                    {s}
                    <button
                      type="button"
                      className="icon-btn"
                      aria-label={'Удалить ' + s}
                      onClick={() => setServices(services.filter((_, j) => j !== i))}
                    >
                      <X size={16} />
                    </button>
                  </div>
                ))}
              </div>
            </>
          )}
          {step === 2 && (
            <>
              <label>
                Описание целевой аудитории
                <textarea
                  rows={7}
                  {...register('target_audience')}
                  placeholder="Владельцы квартир в новостройках Астаны, которые ищут надёжную бригаду для ремонта под ключ..."
                />
              </label>
              <div className="info-box">
                Опишите потребность, тип клиента и ситуацию, в которой он ищет ваши услуги.
              </div>
            </>
          )}
          {step === 3 &&
            (edit ? (
              <div className="info-box">
                Источники можно изменить на отдельной странице проекта. Сохраните обновлённые
                настройки бизнеса.
              </div>
            ) : (
              <>
                <label>
                  Платформа
                  <select
                    value={platform}
                    onChange={(e) => {
                      setPlatform(e.target.value);
                      setSourceId(e.target.value === 'CUSTOM' ? 'demo' : '');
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
                  Название источника
                  <input value={sourceName} onChange={(e) => setSourceName(e.target.value)} />
                </label>
                <label>
                  {platform === 'CUSTOM'
                    ? 'Идентификатор демо'
                    : platform === 'YOUTUBE'
                      ? 'ID видео или канала YouTube'
                      : 'Ссылка или @username (требуется подключение интеграции)'}
                  <input
                    value={sourceId}
                    onChange={(e) => setSourceId(e.target.value)}
                    placeholder="ID видео или UC…"
                  />
                </label>
                <div className="info-box">
                  Без ключа YouTube API используются демонстрационные комментарии. Источник можно
                  добавить позже, оставив идентификатор пустым.
                </div>
              </>
            ))}
          <div className="wizard-actions">
            <button
              type="button"
              className="btn"
              onClick={() => (step ? setStep(step - 1) : router.back())}
            >
              <ArrowLeft size={16} />
              {step ? 'Назад' : 'Отмена'}
            </button>
            {step < 3 ? (
              <button
                className="btn primary"
                type="button"
                onClick={async () => {
                  if (step === 0 && !(await trigger('name'))) return;
                  if (step === 1 && !services.length) {
                    notify('Добавьте хотя бы одну услугу', true);
                    return;
                  }
                  setStep(step + 1);
                }}
              >
                Продолжить
                <ArrowRight size={16} />
              </button>
            ) : (
              <Submit busy={isSubmitting}>{edit ? 'Сохранить' : 'Создать проект'}</Submit>
            )}
          </div>
        </form>
      </div>
    </>
  );
}
