from dataclasses import dataclass, field
from pathlib import Path


@dataclass(slots=True)
class Settings:
    app_home: Path = field(default_factory=lambda: Path.home() / ".yeem")
    db_path: Path = field(default_factory=lambda: Path.home() / ".yeem" / "yeem.db")
    config_path: Path = field(default_factory=lambda: Path.home() / ".yeem" / "config.json")
    backups_dir: Path = field(default_factory=lambda: Path.home() / ".yeem" / "backups")
    session_timeout_seconds: int = 15 * 60
    keychain_service_name: str = "YEEM"
    splitwise_base_url: str = "https://secure.splitwise.com/api/v3.0"
    cors_origins: list[str] = field(default_factory=lambda: ["http://localhost:5173"])
    dry_run_splitwise: bool = False


settings = Settings()


def ensure_app_dirs() -> None:
    settings.app_home.mkdir(parents=True, exist_ok=True)
    settings.backups_dir.mkdir(parents=True, exist_ok=True)
