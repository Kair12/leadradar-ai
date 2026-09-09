'use client';
import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import {
  LayoutDashboard,
  UsersRound,
  FolderOpen,
  Radio,
  Zap,
  Plug,
  Settings,
  PanelLeftClose,
  Menu,
  LogOut,
  ChevronDown,
  ArrowUpRight,
  Search,
} from 'lucide-react';
import { useApp } from './providers';
import { Brand, Loading } from './ui';
const links = [
  ['/dashboard', 'Обзор', LayoutDashboard],
  ['/leads', 'Лиды', UsersRound],
  ['/projects', 'Проекты', FolderOpen],
  ['/sources', 'Источники', Radio],
  ['/automations', 'Автоматизации', Zap],
  ['/integrations', 'Интеграции', Plug],
] as const;
export function Shell({ children }: { children: React.ReactNode }) {
  const { user, workspace, workspaces, selectWorkspace, ready, logout } = useApp();
  const path = usePathname();
  const [collapsed, setCollapsed] = useState(false),
    [mobile, setMobile] = useState(false);
  if (!ready || !user) return <Loading />;
  return (
    <div className={'app ' + (collapsed ? 'collapsed ' : '') + (mobile ? 'nav-open' : '')}>
      <aside className="sidebar">
        <Link href="/dashboard">
          <Brand />
        </Link>
        <div className="workspace-switch">
          <span className="workspace-avatar">{workspace?.name[0] || 'W'}</span>
          <label>
            <small>Рабочее пространство</small>
            <select
              aria-label="Рабочее пространство"
              value={workspace?.id || ''}
              onChange={(e) => selectWorkspace(e.target.value)}
            >
              {workspaces.length ? (
                workspaces.map((w) => (
                  <option key={w.id} value={w.id}>
                    {w.name}
                  </option>
                ))
              ) : (
                <option>Создайте Workspace</option>
              )}
            </select>
          </label>
          <ChevronDown size={14} />
        </div>
        <div className="nav-caption">ПЛАТФОРМА</div>
        <nav>
          {links.map(([href, name, Icon]) => (
            <Link
              onClick={() => setMobile(false)}
              title={name}
              key={href}
              href={href}
              className={path.startsWith(href) ? 'active' : ''}
            >
              <Icon size={19} />
              <span>{name}</span>
              {path.startsWith(href) && <i />}
            </Link>
          ))}
        </nav>
        <div className="sidebar-bottom">
          <div className="sidebar-note">
            <span className="live-dot" /> От обсуждения к клиенту
            <p>Ваш следующий клиент уже задаёт вопросы.</p>
            <Link href="/sources">
              Подключить источник <ArrowUpRight size={15} />
            </Link>
          </div>
          <Link
            className={'settings-link ' + (path === '/settings' ? 'active' : '')}
            href="/settings"
          >
            <Settings size={19} />
            <span>Настройки</span>
          </Link>
          <div className="profile">
            <span className="avatar">{user.full_name.slice(0, 2).toUpperCase()}</span>
            <div>
              <strong>{user.full_name}</strong>
              <small>{workspace?.role === 'OWNER' ? 'Владелец' : 'Участник'}</small>
            </div>
            <button title="Выйти" className="icon-btn" onClick={logout}>
              <LogOut size={17} />
            </button>
          </div>
        </div>
      </aside>
      <div className="app-main">
        <header className="topbar">
          <div className="breadcrumb">
            <button
              className="icon-btn desktop-toggle"
              aria-label="Свернуть меню"
              onClick={() => setCollapsed(!collapsed)}
            >
              <PanelLeftClose size={18} />
            </button>
            <button
              className="icon-btn mobile-toggle"
              aria-label="Открыть меню"
              onClick={() => setMobile(!mobile)}
            >
              <Menu size={20} />
            </button>
            <span>Рабочее пространство</span>
            <span>/</span>
            <b>{links.find(([href]) => path.startsWith(href))?.[1] || 'Настройки'}</b>
          </div>
          <div className="top-actions">
            <Link href="/leads" className="icon-btn" aria-label="Поиск лидов">
              <Search size={18} />
            </Link>
            <span className="environment">
              <i /> Рабочая среда
            </span>
            <span className="avatar small">{user.full_name[0]}</span>
          </div>
        </header>
        <main>{children}</main>
        <footer>
          LeadRadar AI <span>Find customers before they find your competitors.</span>
        </footer>
      </div>
    </div>
  );
}
