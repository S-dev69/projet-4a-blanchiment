import { useEffect, useState } from 'react';
import { errorMessage, get } from './client';

interface State<T> {
  path: string | null;
  data: T | null;
  error: string | null;
}

// path null : pas d'appel. data null : en cours
export function useApi<T>(path: string | null): { data: T | null; error: string | null } {
  const [state, setState] = useState<State<T>>({ path: null, data: null, error: null });

  useEffect(() => {
    if (path === null) return;
    let active = true;
    get<T>(path).then(
      (data) => active && setState({ path, data, error: null }),
      (error: unknown) => active && setState({ path, data: null, error: errorMessage(error) }),
    );
    return () => {
      active = false;
    };
  }, [path]);

  return state.path === path ? state : { data: null, error: null };
}
