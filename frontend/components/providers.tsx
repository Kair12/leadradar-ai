'use client';
import { QueryClient, QueryClientProvider, useQuery, useQueryClient } from '@tanstack/react-query';
import { createContext, useContext, useEffect, useState, useCallback } from 'react';
import { api, restore, send, setToken } from '@/lib/api';
import type { User, Workspace } from '@/lib/types';
import { usePathname, useRouter } from 'next/navigation';

type Context = {
  user: User | null;
  workspace: Workspace | undefined;
  workspaces: Workspace[];
  selectWorkspace: (id: string) => void;
  ready: boolean;
  logout: () => void;
  notify: (message: string, error?: boolean) => void;
};
const AppContext = createContext<Context>(null!);
export const useApp = () => useContext(AppContext);
function Session({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null),
    [ready, setReady] = useState(false),
    [selected, setSelected] = useState(''),
    [toast, setToast] = useState<{ message: string; error: boolean } | null>(null);
  const path = usePathname(),
    router = useRouter(),
    qc = useQueryClient();
  const publicPage = path === '/login' || path === '/register';
  useEffect(() => {
    setSelected(sessionStorage.getItem('workspace') || '');
    restore().then(async (ok) => {
      if (ok) {
        try {
          setUser(await api<User>('/auth/me'));
        } catch {
          setUser(null);
        }
      }
      setReady(true);
    });
  }, []);
  const { data: workspaces = [] } = useQuery({
    queryKey: ['workspaces', user?.id],
    queryFn: () => api<Workspace[]>('/workspaces'),
    enabled: !!user,
  });
  const workspace = workspaces.find((w) => w.id === selected) || workspaces[0];
  useEffect(() => {
    if (ready && !user && !publicPage) router.replace('/login');
    if (ready && user && publicPage) router.replace('/dashboard');
  }, [ready, user, publicPage, router]);
  const notify = useCallback((message: string, error = false) => setToast({ message, error }), []);
  useEffect(() => {
    if (toast) {
      const t = setTimeout(() => setToast(null), 5000);
      return () => clearTimeout(t);
    }
  }, [toast]);
  async function logout() {
    await api('/auth/logout', send('POST'));
    setToken(null);
    setUser(null);
    qc.clear();
    router.replace('/login');
  }
  return (
    <AppContext.Provider
      value={{
        user,
        workspace,
        workspaces,
        selectWorkspace: (id) => {
          setSelected(id);
          sessionStorage.setItem('workspace', id);
        },
        ready,
        logout,
        notify,
      }}
    >
      {children}
      {toast && (
        <div className={'toast ' + (toast.error ? 'error' : '')} role="status">
          {toast.message}
          <button aria-label="Закрыть уведомление" onClick={() => setToast(null)}>
            ×
          </button>
        </div>
      )}
    </AppContext.Provider>
  );
}
export function Providers({ children }: { children: React.ReactNode }) {
  const [client] = useState(
    () => new QueryClient({ defaultOptions: { queries: { retry: 1, staleTime: 15000 } } }),
  );
  return (
    <QueryClientProvider client={client}>
      <Session>{children}</Session>
    </QueryClientProvider>
  );
}
