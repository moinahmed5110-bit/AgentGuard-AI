import os
from dataclasses import dataclass
from pathlib import Path


def _flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in {"1", "true", "yes"}


@dataclass(frozen=True)
class Settings:
    database_path: Path
    agntid_mcp_url: str
    agntid_agent_id: str
    agntid_user_id: str
    agntid_access_token: str | None
    agntid_timeout_seconds: float
    agntid_enabled: bool
    llm_provider: str
    openai_api_key: str | None
    openai_base_url: str
    openai_model: str
    cors_origins: tuple[str, ...]

    @classmethod
    def from_env(cls) -> "Settings":
        root = Path(__file__).resolve().parents[2]
        db_path = Path(os.getenv("AGENTGUARD_DB", str(root / "data" / "agentguard.db")))
        return cls(
            database_path=db_path,
            agntid_mcp_url=os.getenv("AGNTID_MCP_URL", "http://127.0.0.1:8082/mcp"),
            agntid_agent_id=os.getenv("AGNTID_AGENT_ID", "agentguard-ops-analyst"),
            agntid_user_id=os.getenv("AGNTID_USER_ID", "analyst-01"),
            agntid_access_token=os.getenv("AGNTID_ACCESS_TOKEN") or None,
            agntid_timeout_seconds=float(os.getenv("AGNTID_REQUEST_TIMEOUT_SECONDS", "8")),
            agntid_enabled=_flag("AGNTID_ENABLED"),
            llm_provider=os.getenv("LLM_PROVIDER", "deterministic").strip().lower(),
            openai_api_key=os.getenv("OPENAI_API_KEY") or None,
            openai_base_url=os.getenv(
                "OPENAI_BASE_URL", "https://api.openai.com/v1"
            ).rstrip("/"),
            openai_model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
            cors_origins=tuple(
                origin.strip()
                for origin in os.getenv(
                    "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
                ).split(",")
                if origin.strip()
            ),
        )


settings = Settings.from_env()
