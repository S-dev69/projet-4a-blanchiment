import { Link } from 'react-router-dom';
import PageHeader from '../components/PageHeader';

export default function NotFound() {
  return (
    <>
      <PageHeader title="Page introuvable" />
      <Link className="text-link" to="/">
        Retour au tableau de bord
      </Link>
    </>
  );
}
