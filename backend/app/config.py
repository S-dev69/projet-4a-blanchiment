from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    graph_backend: str = "memory"  # "memory" | "neo4j"
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "password"
    neo4j_database: str = "neo4j"
    data_dir: str = "data"
    risk_scorer: str = "app.services.risk:HeuristicRiskScorer"
    cors_origins: str = "http://localhost:5173,http://localhost:3000"
    max_graph_edges: int = 500_000
    batch_size: int = 5000

    @property
    def cors_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
