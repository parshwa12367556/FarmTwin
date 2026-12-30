"""Application configuration for FarmTwin backend (M01).

All secrets and tunable limits come from environment variables (FT_*).
No secret value or password is hard-coded in this file.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_prefix="FT_",
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    environment: str = Field(default="development")
    # PostgreSQL is the active database target. SQLite remains supported only
    # for documented historical migration tooling and the isolated test suite.
    database_url: str = Field(default="postgresql+psycopg://localhost:5432/farmtwin")
    db_pool_size: int = Field(default=5, ge=1, le=100)
    db_pool_max_overflow: int = Field(default=10, ge=0, le=100)
    db_pool_timeout: int = Field(default=30, ge=1, le=300)
    db_pool_recycle: int = Field(default=1800, ge=0, le=86400)
    secret_key: str = Field(default="")

    access_token_minutes: int = Field(default=30, ge=1, le=1440)
    refresh_token_days: int = Field(default=7, ge=1, le=365)
    max_sessions_per_user: int = Field(default=5, ge=1, le=100)

    password_min_length: int = Field(default=12, ge=12, le=128)
    password_max_length: int = Field(default=128, ge=12, le=1024)
    password_history_count: int = Field(default=3, ge=1, le=20)

    max_failed_logins: int = Field(default=5, ge=2, le=50)
    failure_window_minutes: int = Field(default=15, ge=1, le=1440)
    lockout_minutes: int = Field(default=15, ge=1, le=1440)
    login_rate_limit_per_minute: int = Field(default=10, ge=1, le=1000)

    reset_token_minutes: int = Field(default=15, ge=1, le=1440)
    expose_reset_token: bool = Field(default=False)

    mfa_issuer: str = Field(default="FarmTwin")
    mfa_required_roles: str = Field(default="")

    allow_custom_roles: bool = Field(default=False)

    # M02 Robot and Device Management
    heartbeat_timeout_seconds: int = Field(default=15, ge=1, le=3600)
    heartbeat_max_clock_skew_seconds: int = Field(default=300, ge=0, le=3600)
    heartbeat_rate_limit_per_minute: int = Field(default=60, ge=1, le=10000)
    device_auth_rate_limit_per_minute: int = Field(default=60, ge=1, le=10000)
    heartbeat_max_request_body_bytes: int = Field(default=4096, ge=256, le=65536)
    device_config_max_bytes: int = Field(default=4096, ge=16, le=65536)

    # M03 Main Dashboard
    dashboard_rate_limit_per_minute: int = Field(default=120, ge=1, le=10000)

    # M04 Soil Monitoring
    soil_stale_timeout_seconds: int = Field(default=30, ge=1, le=86400)
    soil_ingest_rate_limit_per_minute: int = Field(default=120, ge=1, le=10000)
    soil_rate_limit_per_minute: int = Field(default=120, ge=1, le=10000)
    soil_telemetry_max_request_body_bytes: int = Field(
        default=4096, ge=256, le=65536
    )

    # M05 Environmental Monitoring
    environment_stale_timeout_seconds: int = Field(default=30, ge=1, le=86400)
    environment_ingest_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    environment_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    environment_telemetry_max_request_body_bytes: int = Field(
        default=4096, ge=256, le=65536
    )

    # M06 Robot Movement and Control
    movement_command_expiry_seconds: int = Field(
        default=30, ge=1, le=3600
    )
    movement_command_timeout_seconds: int = Field(
        default=10, ge=1, le=3600
    )
    movement_min_speed_percent: int = Field(default=1, ge=1, le=100)
    movement_max_speed_percent: int = Field(default=100, ge=1, le=100)
    movement_max_duration_seconds: int = Field(default=300, ge=1, le=300)
    movement_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    movement_ingest_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    movement_device_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    movement_read_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    movement_user_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    movement_robot_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )

    # M07 GPS Tracking and Farm Mapping
    location_stale_timeout_seconds: int = Field(default=300, ge=1, le=86400)
    location_ingest_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    location_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    location_telemetry_max_request_body_bytes: int = Field(
        default=4096, ge=256, le=65536
    )

    # M11 Real-Time Digital Twin
    digital_twin_rate_limit_per_minute: int = Field(
        default=120, ge=1, le=10000
    )
    # Interval between lightweight state-refresh events on the interim SSE
    # stream so client freshness labels age correctly without extra polling.
    digital_twin_stream_refresh_seconds: int = Field(default=30, ge=5, le=3600)

    # M12 MQTT communication
    mqtt_enabled: bool = Field(default=False)
    mqtt_broker_host: str = Field(default="localhost", max_length=255)
    mqtt_broker_port: int = Field(default=8883, ge=1, le=65535)
    mqtt_client_id: str = Field(default="farmtwin-backend", min_length=1, max_length=128)
    mqtt_username: str = Field(default="", max_length=255)
    mqtt_password: str = Field(default="", max_length=4096)
    mqtt_tls_enabled: bool = Field(default=True)
    mqtt_ca_cert_path: str = Field(default="", max_length=1024)
    mqtt_client_cert_path: str = Field(default="", max_length=1024)
    mqtt_client_key_path: str = Field(default="", max_length=1024)
    mqtt_keepalive_seconds: int = Field(default=60, ge=5, le=3600)
    mqtt_connection_timeout_seconds: int = Field(default=10, ge=1, le=300)
    mqtt_reconnect_delay_seconds: int = Field(default=5, ge=1, le=3600)
    mqtt_qos: int = Field(default=1, ge=0, le=2)
    mqtt_telemetry_max_bytes: int = Field(default=65536, ge=256, le=1048576)

    cors_origins: str = Field(
        default="http://localhost:3000,http://127.0.0.1:3000,http://localhost:8000"
    )
    trusted_hosts: str = Field(default="localhost,127.0.0.1,testserver")
    # Only these reverse-proxy IPs may supply X-Forwarded-For. Empty means
    # ignore the header and use the socket peer address (local demo default).
    trusted_proxy_ips: str = Field(default="")
    max_request_body_bytes: int = Field(default=1_048_576, ge=1024, le=10_485_760)
    login_max_request_body_bytes: int = Field(default=16_384, ge=256, le=1_048_576)

    @field_validator("secret_key")
    @classmethod
    def _check_secret_key(cls, value: str) -> str:
        if not value or len(value) < 32:
            raise ValueError("FT_SECRET_KEY must be set to at least 32 characters")
        return value

    @property
    def cors_origin_list(self) -> list[str]:
        return [item.strip() for item in self.cors_origins.split(",") if item.strip()]

    @property
    def trusted_host_list(self) -> list[str]:
        return [item.strip() for item in self.trusted_hosts.split(",") if item.strip()]

    @property
    def trusted_proxy_ip_list(self) -> list[str]:
        return [
            item.strip()
            for item in self.trusted_proxy_ips.split(",")
            if item.strip()
        ]

    @property
    def mfa_required_role_list(self) -> list[str]:
        return [item.strip() for item in self.mfa_required_roles.split(",") if item.strip()]


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    return Settings()
