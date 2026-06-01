from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "AI GPU Commerce API"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    # DeepSeek（阶段 2+ Agent 使用，阶段 1 仅预置配置）
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-chat"

    chroma_persist_dir: str = "data/chroma"
    chroma_collection: str = "gpu_knowledge"

    database_url: str = (
        "postgresql+psycopg://gpu:gpu@localhost:5432/gpu_commerce"
    )
    use_database: bool = True

    jwt_secret: str = "change-me-in-production-use-long-random-string"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60 * 24 * 7  # 7 days
    password_reset_expire_minutes: int = 60
    # 演示环境：忘记密码接口在邮箱存在时返回 reset_token（生产应发邮件，不返回令牌）
    password_reset_expose_token: bool = True

    # 默认商家账号（启动时自动创建，仅一个平台商家）
    merchant_username: str = "merchant"
    merchant_password: str = "merchant123"
    merchant_display_name: str = "GPU Commerce 官方店"

    credit_penalty_per_refund: int = 15
    credit_default_score: int = 100


settings = Settings()
