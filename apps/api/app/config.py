import os
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def _load_env_file() -> None:
    path = ROOT / ".env"
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


_load_env_file()


def _flag(name: str) -> bool:
    return os.getenv(name, "").strip().lower() in {"1", "true", "yes"}


def _router_proxy_key() -> str | None:
    configured = os.getenv("ROUTER_PROXY_API_KEY")
    if configured:
        return configured
    path = Path(os.getenv("ROUTER_PROXY_KEY_FILE", str(ROOT / ".router-proxy-key")))
    if not path.is_absolute():
        path = ROOT / path
    if not path.exists():
        return None
    key = path.read_text(encoding="utf-8").strip()
    return key or None


@dataclass(frozen=True)
class Settings:
    database_path: Path
    agntid_mcp_url: str
    agntid_agent_id: str
    agntid_user_id: str
    agntid_tool_prefix: str
    agntid_access_token: str | None
    agntid_timeout_seconds: float
    agntid_enabled: bool
    llm_provider: str
    openai_api_key: str | None
    openai_base_url: str
    openai_model: str
    command_code_api_key: str | None
    router_upstream_base_url: str
    router_proxy_key_file: Path
    router_port: int
    cors_origins: tuple[str, ...]

    @classmethod
    def from_env(cls) -> "Settings":
        db_path = Path(os.getenv("AGENTGUARD_DB", str(ROOT / "data" / "agentguard.db")))
        if not db_path.is_absolute():
            db_path = ROOT / db_path
        proxy_key_path = Path(
            os.getenv("ROUTER_PROXY_KEY_FILE", str(ROOT / ".router-proxy-key"))
        )
        if not proxy_key_path.is_absolute():
            proxy_key_path = ROOT / proxy_key_path
        return cls(
            database_path=db_path,
            agntid_mcp_url=os.getenv("AGNTID_MCP_URL", "http://127.0.0.1:8082/mcp"),
            agntid_agent_id=os.getenv("AGNTID_AGENT_ID", "agentguard-ops-analyst"),
            agntid_user_id=os.getenv("AGNTID_USER_ID", "analyst-01"),
            agntid_tool_prefix=os.getenv("AGNTID_TOOL_PREFIX", "agentguard"),
            agntid_access_token=os.getenv("AGNTID_ACCESS_TOKEN") or None,
            agntid_timeout_seconds=float(os.getenv("AGNTID_REQUEST_TIMEOUT_SECONDS", "30")),
            agntid_enabled=_flag("AGNTID_ENABLED"),
            llm_provider=os.getenv("LLM_PROVIDER", "deterministic").strip().lower(),
            openai_api_key=_router_proxy_key(),
            openai_base_url=os.getenv(
                "OPENAI_BASE_URL", "http://127.0.0.1:8010/v1"
            ).rstrip("/"),
            openai_model=os.getenv("OPENAI_MODEL", "deepseek/deepseek-v4.1-flash"),
            command_code_api_key=os.getenv("COMMAND_CODE_API_KEY") or None,
            router_upstream_base_url=os.getenv(
                "ROUTER_UPSTREAM_BASE_URL", "https://api.commandcode.ai/provider/v1"
            ).rstrip("/"),
            router_proxy_key_file=proxy_key_path,
            router_port=int(os.getenv("ROUTER_PORT", "8010")),
            cors_origins=tuple(
                origin.strip()
                for origin in os.getenv(
                    "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
                ).split(",")
                if origin.strip()
            ),
        )


settings = Settings.from_env()
