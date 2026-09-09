'use client';
import { useState, useEffect } from 'react';
import { useQuery, useQueryClient } from '@tanstack/react-query';
import { api, send } from '@/lib/api';
import { useApp } from '@/components/providers';
type Job = { id: string; status: string; error: string | null };
export function useJob() {
  const [id, setId] = useState<string | null>(null),
    [starting, setStarting] = useState(false);
  const { notify } = useApp();
  const qc = useQueryClient();
  const q = useQuery({
    queryKey: ['job', id],
    queryFn: () => api<Job>('/jobs/' + id),
    enabled: !!id,
    refetchInterval: (query) =>
      ['COMPLETED', 'FAILED'].includes(query.state.data?.status || '') ? false : 2000,
  });
  useEffect(() => {
    if (q.data && ['COMPLETED', 'FAILED'].includes(q.data.status)) {
      notify(
        q.data.status === 'COMPLETED' ? 'Задание завершено' : q.data.error || 'Ошибка задания',
        q.data.status === 'FAILED',
      );
      qc.invalidateQueries({ predicate: (query) => query.queryKey[0] !== 'job' });
      setId(null);
    }
  }, [q.data, notify, qc]);
  return {
    busy: starting || !!id,
    error: q.error,
    start: async (path: string) => {
      setStarting(true);
      try {
        const job = await api<{ job_id: string }>(path, send('POST'));
        setId(job.job_id);
        notify('Задание добавлено в очередь');
      } catch (e) {
        notify((e as Error).message, true);
      } finally {
        setStarting(false);
      }
    },
  };
}
