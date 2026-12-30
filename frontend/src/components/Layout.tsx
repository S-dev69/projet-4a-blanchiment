import { useState, type ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import { FlaskConical, LayoutDashboard, Menu, Moon, Search, Shield, ShieldCheck, Sun, Users, X } from 'lucide-react';
import { IS_MOCK } from '../api/client';
import { useTheme } from '../context/theme';

const NAV_ITEMS = [
  { to: '/', icon: LayoutDashboard, label: 'Dashboard' },
  { to: '/recherche', icon: Search, label: 'Recherche' },
  { to: '/communautes', icon: Users, label: 'Communautés' },
  { to: '/robustesse', icon: ShieldCheck, label: 'Robustesse' },
  { to: '/simulateur', icon: FlaskConical, label: 'Simulateur' },
];

function Brand() {
  return (
    <div className="flex items-center gap-2.5">
      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-indigo-500 to-violet-500 shadow-lg shadow-indigo-500/30">
        <Shield size={18} color="white" />
      </div>
      <div className="leading-tight">
        <div className="text-sm font-bold text-slate-100">AML Detect</div>
        <div className="text-xs text-slate-400">Réseau bancaire</div>
      </div>
    </div>
  );
}

export default function Layout({ children }: { children: ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="min-h-screen lg:pl-56">
      <aside className="sticky top-0 z-50 bg-sidebar lg:fixed lg:inset-y-0 lg:left-0 lg:flex lg:w-56 lg:flex-col">
        <div className="flex items-center justify-between border-b border-white/10 px-4 py-3 lg:py-5">
          <Brand />
          <button
            className="rounded-lg p-2 text-slate-300 lg:hidden"
            onClick={() => setMenuOpen((open) => !open)}
            aria-expanded={menuOpen}
            aria-label="Menu"
          >
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        <div className={`${menuOpen ? 'block' : 'hidden'} lg:flex lg:flex-1 lg:flex-col`}>
          <nav className="flex flex-col gap-0.5 p-3 lg:flex-1">
            {NAV_ITEMS.map(({ to, icon: Icon, label }) => (
              <NavLink key={to} to={to} end={to === '/'} className="nav-link" onClick={() => setMenuOpen(false)}>
                <Icon size={16} />
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="border-t border-white/10 p-3">
            <button onClick={toggleTheme} className="nav-link w-full">
              {theme === 'dark' ? <Sun size={15} /> : <Moon size={15} />}
              {theme === 'dark' ? 'Mode clair' : 'Mode sombre'}
            </button>
            <div className="mt-2 text-center text-xs text-slate-500">Projet tutoré 4A</div>
          </div>
        </div>
      </aside>

      <main className="mx-auto max-w-7xl p-4 sm:p-6 lg:p-8">
        {IS_MOCK && (
          <p className="notice mb-4">
            Mode démo sans backend : ce sont des données d’exemple enregistrées, et plusieurs fonctions sont limitées.
          </p>
        )}
        {children}
      </main>
    </div>
  );
}
