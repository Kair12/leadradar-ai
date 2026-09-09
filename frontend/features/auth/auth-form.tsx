'use client';
import Link from 'next/link';
import { useState } from 'react';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { ArrowRight, Check, Radio, MessageCircle, UsersRound } from 'lucide-react';
import { Brand, Submit } from '@/components/ui';
import { api, send } from '@/lib/api';
const schema = z.object({
  email: z.email('Введите корректный email'),
  password: z.string().min(1, 'Введите пароль'),
  full_name: z.string().optional(),
});
export function AuthForm({ registerMode = false }: { registerMode?: boolean }) {
  const [error, setError] = useState('');
  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof schema>>({ resolver: zodResolver(schema) });
  async function submit(data: z.infer<typeof schema>) {
    setError('');
    if (registerMode && (data.password.length < 10 || !data.full_name?.trim())) {
      setError('Укажите имя и пароль не короче 10 символов');
      return;
    }
    try {
      await api(
        registerMode ? '/auth/register' : '/auth/login',
        send('POST', registerMode ? data : { email: data.email, password: data.password }),
      );
      window.location.assign('/dashboard');
    } catch (e) {
      setError((e as Error).message);
    }
  }
  return (
    <div className="auth-page">
      <section className="auth-story">
        <Brand />
        <div>
          <div className="eyebrow">СЛУШАЙТЕ РЫНОК. НАХОДИТЕ КЛИЕНТОВ.</div>
          <h1>
            Хорошие лиды
            <br />
            начинаются
            <br />
            <em>с разговора.</em>
          </h1>
          <p>Превращайте публичные обсуждения в новые возможности для вашего бизнеса.</p>
          <div className="auth-flow">
            <Radio />
            <span />
            <MessageCircle />
            <span />
            <UsersRound />
          </div>
          <ul>
            <li>
              <Check size={17} /> Мониторинг комментариев
            </li>
            <li>
              <Check size={17} /> Анализ намерений и Lead Score
            </li>
            <li>
              <Check size={17} /> Передача в вашу CRM
            </li>
          </ul>
        </div>
        <small>LeadRadar AI · Find customers before your competitors.</small>
      </section>
      <section className="auth-form">
        <div className="auth-box">
          <span className="badge active">ВАШ НОВЫЙ КАНАЛ РОСТА</span>
          <h2>{registerMode ? 'Создайте аккаунт' : 'С возвращением'}</h2>
          <p>
            {registerMode
              ? 'Начните находить клиентов в публичных обсуждениях.'
              : 'Войдите, чтобы увидеть новые возможности.'}
          </p>
          <form onSubmit={handleSubmit(submit)}>
            {registerMode && (
              <label>
                Ваше имя
                <input
                  {...register('full_name')}
                  autoComplete="name"
                  placeholder="Александр Иванов"
                />
              </label>
            )}
            <label>
              Email
              <input {...register('email')} autoComplete="email" placeholder="you@company.com" />
              {errors.email && <small className="field-error">{errors.email.message}</small>}
            </label>
            <label>
              Пароль
              <input
                type="password"
                {...register('password')}
                autoComplete={registerMode ? 'new-password' : 'current-password'}
                placeholder={registerMode ? 'Не менее 10 символов' : 'Введите пароль'}
              />
            </label>
            {error && (
              <div className="form-error" role="alert">
                {error}
              </div>
            )}
            <Submit busy={isSubmitting}>
              {registerMode ? 'Создать аккаунт' : 'Войти в аккаунт'}
              <ArrowRight size={17} />
            </Submit>
          </form>
          <div className="auth-alternate">
            {registerMode ? 'Уже есть аккаунт?' : 'Впервые здесь?'}{' '}
            <Link href={registerMode ? '/login' : '/register'}>
              {registerMode ? 'Войти' : 'Зарегистрироваться'}
            </Link>
          </div>
          <p className="auth-hint">
            Демо-аккаунт создаётся командой seed. Пароль будет показан в терминале.
          </p>
        </div>
      </section>
    </div>
  );
}
