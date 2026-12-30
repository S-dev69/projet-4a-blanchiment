# Front : détection de blanchiment

Interface React + TypeScript + Tailwind du projet tutoré. Elle lit les données de l'API décrite dans [API.md](API.md).

## Lancer

Node.js 20.19 ou plus récent.

```
npm install
npm run dev        # :5173, backend requis sur :8000
npm run dev:mock   # sans backend, données d'exemple
```

Le serveur de développement transmet `/api/...` au backend (`http://127.0.0.1:8000`). Autre adresse :
variable d'environnement `API_URL`. Si le backend tourne sous Windows et le front sous WSL, `127.0.0.1`
ne désigne pas la même machine : lancer les deux du même côté.

## Vérifier avant de pousser

```
npm run lint
npm run build
```

## Organisation (`src/`)

| Dossier | Contenu |
|---|---|
| `api/` | types du contrat, appels à l'API, données du mode démo |
| `pages/` | Dashboard, Recherche, Compte, Communautés, Robustesse, Simulateur |
| `components/` | graphe, courbes, tableaux, mise en page |
| `context/` | thème clair ou sombre |
| `lib/` | formats et libellés |
