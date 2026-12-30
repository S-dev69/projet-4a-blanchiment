import { BrowserRouter, Route, Routes } from 'react-router-dom';
import Layout from './components/Layout';
import { ThemeProvider } from './context/ThemeContext';
import Account from './pages/Account';
import Communities from './pages/Communities';
import Dashboard from './pages/Dashboard';
import NotFound from './pages/NotFound';
import Robustness from './pages/Robustness';
import Search from './pages/Search';
import Simulator from './pages/Simulator';

export default function App() {
  return (
    <ThemeProvider>
      <BrowserRouter>
        <Layout>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/recherche" element={<Search />} />
            <Route path="/comptes/:id" element={<Account />} />
            <Route path="/communautes" element={<Communities />} />
            <Route path="/robustesse" element={<Robustness />} />
            <Route path="/simulateur" element={<Simulator />} />
            <Route path="*" element={<NotFound />} />
          </Routes>
        </Layout>
      </BrowserRouter>
    </ThemeProvider>
  );
}
