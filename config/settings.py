import os
from dataclasses import dataclass
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]


def load_env_file(path: Path = BASE_DIR / ".env") -> None:
    if not path.exists():
        return

    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]

        os.environ.setdefault(key, value)


def env_bool(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def env_int(name: str, default: int) -> int:
    value = os.getenv(name)
    if value is None or not value.strip():
        return default
    return int(value)


@dataclass(frozen=True)
class SmtpSettings:
    host: str
    port: int
    username: str
    password: str
    from_email: str
    from_name: str
    use_starttls: bool
    use_ssl: bool
    timeout_seconds: int
    default_to: str

    @classmethod
    def from_env(cls) -> "SmtpSettings":
        load_env_file()
        username = os.getenv("SMTP_USERNAME", "").strip()
        from_email = os.getenv("SMTP_FROM", username).strip()

        return cls(
            host=os.getenv("SMTP_HOST", "smtp.gmail.com").strip(),
            port=env_int("SMTP_PORT", 587),
            username=username,
            password=os.getenv("SMTP_PASSWORD", ""),
            from_email=from_email,
            from_name=os.getenv("SMTP_FROM_NAME", "TCP Test").strip(),
            use_starttls=env_bool("SMTP_USE_STARTTLS", True),
            use_ssl=env_bool("SMTP_USE_SSL", False),
            timeout_seconds=env_int("SMTP_TIMEOUT_SECONDS", 20),
            default_to=os.getenv("DEFAULT_TO", "").strip(),
        )

    def missing_fields(self) -> list[str]:
        missing = []
        if not self.username:
            missing.append("SMTP_USERNAME")
        if not self.password:
            missing.append("SMTP_PASSWORD")
        if not self.from_email:
            missing.append("SMTP_FROM")
        return missing


@dataclass(frozen=True)
class TcpSettings:
    host: str
    port: int

    @classmethod
    def from_env(cls) -> "TcpSettings":
        load_env_file()
        return cls(
            host=os.getenv("TCP_HOST", "127.0.0.1").strip(),
            port=env_int("TCP_PORT", 2525),
        )