"""Exporte le contrat OpenAPI : python -m scripts.export_openapi  ->  docs/openapi.json

Le frontend peut en générer des types TypeScript : npx openapi-typescript docs/openapi.json -o src/api/types.ts
"""
import json
from pathlib import Path

from app.main import app

out = Path("docs/openapi.json")
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(app.openapi(), indent=2, ensure_ascii=False), encoding="utf-8")
print(f"Écrit : {out}")
