import { useState, type ReactNode } from 'react';
import { NavLink } from 'react-router-dom';
import { Menu, X } from 'lucide-react';
import { IS_MOCK } from '../api/client';
import { useTheme } from '../context/theme';

const NAV_ITEMS = [
  { to: '/', label: 'Tableau de bord' },
  { to: '/recherche', label: 'Recherche' },
  { to: '/communautes', label: 'Communautés' },
  { to: '/robustesse', label: 'Robustesse' },
  { to: '/simulateur', label: 'Simulateur' },
];

export default function Layout({ children }: { children: ReactNode }) {
  const [menuOpen, setMenuOpen] = useState(false);
  const { theme, toggleTheme } = useTheme();

  return (
    <div className="min-h-screen lg:pl-56">
      <aside className="sticky top-0 z-50 bg-sidebar lg:fixed lg:inset-y-0 lg:left-0 lg:flex lg:w-56 lg:flex-col">
        <div className="flex items-center justify-between border-b border-white/10 px-5 py-3 lg:py-4">
          <div className="leading-tight">
            <div className="text-[15px] font-semibold text-white">AML Detect</div>
            <div className="text-xs text-white/60">Conformité anti-blanchiment</div>
          </div>
          <button
            className="p-2 text-white/80 lg:hidden"
            onClick={() => setMenuOpen((open) => !open)}
            aria-expanded={menuOpen}
            aria-label="Menu"
          >
            {menuOpen ? <X size={20} /> : <Menu size={20} />}
          </button>
        </div>

        <div className={`${menuOpen ? 'block' : 'hidden'} lg:flex lg:flex-1 lg:flex-col`}>
          <nav className="flex flex-col py-2 lg:flex-1">
            {NAV_ITEMS.map(({ to, label }) => (
              <NavLink key={to} to={to} end={to === '/'} className="nav-link" onClick={() => setMenuOpen(false)}>
                {label}
              </NavLink>
            ))}
          </nav>
          <div className="border-t border-white/10 py-2">
            <button onClick={toggleTheme} className="nav-link">
              {theme === 'dark' ? 'Mode clair' : 'Mode sombre'}
            </button>
            <div className="px-6 pt-1 text-xs text-white/40">Projet tutoré 4A</div>
          </div>
        </div>
      </aside>

      <main className="mx-auto max-w-7xl p-4 sm:p-6">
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
