'use client';
import { Radar, Plus, ArrowUpRight, X, LoaderCircle } from 'lucide-react';
import { label } from '@/lib/labels';
import Link from 'next/link';
import { useEffect, useRef } from 'react';
export function Brand() {
  return (
    <div className="brand">
      <span className="brand-icon">
        <Radar size={25} />
      </span>
      <span>
        LeadRadar <b>AI</b>
      </span>
    </div>
  );
}
export function Heading({
  eyebrow = 'ВАШ ЦЕНТР РОСТА',
  title,
  subtitle,
  action,
}: {
  eyebrow?: string;
  title: string;
  subtitle?: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="heading">
      <div>
        <div className="eyebrow">{eyebrow}</div>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {action}
    </div>
  );
}
export function Badge({ value }: { value: string }) {
  return (
    <span className={'badge ' + value.toLowerCase()}>
      <i />
      {label(value)}
    </span>
  );
}
export function Score({ value }: { value: number }) {
  return (
    <div className="score">
      <b>{value}</b>
      <div>
        <span style={{ width: `${value}%` }} />
      </div>
    </div>
  );
}
export function Empty({
  title = 'Здесь пока пусто',
  text = 'Создайте проект и подключите источник, чтобы начать находить клиентов.',
  href = '/projects/new',
  action = 'Создать проект',
}: {
  title?: string;
  text?: string;
  href?: string;
  action?: string;
}) {
  return (
    <div className="empty">
      <div className="empty-icon">
        <Radar size={32} />
      </div>
      <h3>{title}</h3>
      <p>{text}</p>
      <Link className="btn primary" href={href}>
        <Plus size={16} />
        {action}
      </Link>
    </div>
  );
}
export function Loading() {
  return (
    <div className="loading" aria-label="Загрузка">
      <div className="skeleton" />
      <div className="skeleton" />
      <div className="skeleton wide" />
    </div>
  );
}
export function ErrorState({ error, retry }: { error: Error; retry?: () => void }) {
  return (
    <div className="error-panel" role="alert">
      <strong>Не удалось загрузить данные</strong>
      <p>{error.message}</p>
      {retry && (
        <button className="btn" onClick={retry}>
          Повторить
        </button>
      )}
    </div>
  );
}
export function Submit({ busy, children }: { busy: boolean; children: React.ReactNode }) {
  return (
    <button className="btn primary" type="submit" disabled={busy}>
      {busy ? <LoaderCircle size={17} className="spin" /> : null}
      {children}
    </button>
  );
}
export function Modal({
  title,
  children,
  onClose,
}: {
  title: string;
  children: React.ReactNode;
  onClose: () => void;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    ref.current?.showModal();
  }, []);
  return (
    <dialog ref={ref} className="modal" onCancel={onClose}>
      <div className="section-head">
        <h2>{title}</h2>
        <button className="icon-btn" onClick={onClose} aria-label="Закрыть">
          <X size={20} />
        </button>
      </div>
      {children}
    </dialog>
  );
}
export function External({ href, children }: { href: string; children: React.ReactNode }) {
  return /^https?:\/\//.test(href) ? (
    <a className="text-link" href={href} target="_blank" rel="noopener noreferrer">
      {children}
      <ArrowUpRight size={14} />
    </a>
  ) : (
    <span className="muted">{children} · демо</span>
  );
}
