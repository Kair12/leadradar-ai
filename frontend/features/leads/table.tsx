'use client';
import Link from 'next/link';
import { ArrowUpRight, Youtube } from 'lucide-react';
import { Badge, Score, External } from '@/components/ui';
import type { Lead } from '@/lib/types';
import { label, date } from '@/lib/labels';
export function LeadTable({ leads, compact = false }: { leads: Lead[]; compact?: boolean }) {
  return (
    <div className="table-scroll">
      <table className="lead-table">
        <thead>
          <tr>
            <th>Лид / комментарий</th>
            <th>Намерение</th>
            {!compact && (
              <>
                <th>Продукт</th>
                <th>Платформа</th>
              </>
            )}
            <th>Score</th>
            <th>Температура</th>
            {!compact && <th>География</th>}
            <th>Статус</th>
            {!compact && <th>Дата</th>}
            <th>
              <span className="sr-only">Открыть</span>
            </th>
          </tr>
        </thead>
        <tbody>
          {leads.map((lead, i) => (
            <tr key={lead.id}>
              <td>
                <Link href={'/leads/' + lead.id} className="lead-person">
                  <span className={'avatar color-' + (i % 5)}>
                    {lead.comment.author_name.slice(0, 2).toUpperCase()}
                  </span>
                  <div>
                    <strong>
                      {lead.comment.author_name || lead.comment.author_username || 'Пользователь'}
                    </strong>
                    <p title={lead.comment.text}>{lead.comment.text}</p>
                  </div>
                </Link>
              </td>
              <td>
                <span className="intent">{label(lead.analysis.intent)}</span>
              </td>
              {!compact && (
                <>
                  <td className="muted">{lead.analysis.product || '—'}</td>
                  <td>
                    <span className="platform">
                      <Youtube size={16} />
                      {label(lead.source.platform)}
                    </span>
                  </td>
                </>
              )}
              <td>
                <Score value={lead.lead_score} />
              </td>
              <td>
                <Badge value={lead.temperature} />
              </td>
              {!compact && <td>{lead.analysis.location || '—'}</td>}
              <td>
                <span className="status-label">{label(lead.status)}</span>
              </td>
              {!compact && <td className="muted nowrap">{date(lead.created_at)}</td>}
              <td>
                {lead.comment.url && <External href={lead.comment.url}>Оригинал</External>}
                <Link
                  className="icon-btn"
                  aria-label={'Открыть ' + lead.comment.author_name}
                  href={'/leads/' + lead.id}
                >
                  <ArrowUpRight size={17} />
                </Link>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
