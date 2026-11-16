from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str = "sqlite:///./yingji_mvp.db"
    secret_key: str = "change-me"
    storage_dir: str = "./storage"
    auth_cookie_secure: bool = False
    setup_enabled: bool = True
    classroom_origins: str = ""  # Comma-separated explicit classroom frontend origins; never wildcard.
    trusted_proxy_ips: str = ""  # Comma-separated explicit reverse-proxy peer IPs; empty = trust nothing, use the raw TCP peer.

    # 大模型服务：支持 deepseek / kimi 两个 OpenAI 兼容 provider，用 llm_provider 切换。
    llm_provider: str = "deepseek"

    deepseek_api_key: str = ""
    deepseek_api_base: str = "https://api.deepseek.com"
    deepseek_model: str = "deepseek-flash"

    kimi_api_key: str = ""
    kimi_api_base: str = "https://api.moonshot.cn/v1"
    kimi_model: str = "kimi-k2-0711-preview"

    # 多元感知识别服务（内网 YOLO）；留空表示未接入，页面只显示预设示例。
    perception_url: str = ""
    perception_token: str = ""

    # 第十二节·性能目标（开发目标，非绝对保证）
    plan_generation_timeout_seconds: int = 60
    task_generation_timeout_seconds: int = 30
    report_generation_timeout_seconds: int = 60
    knowledge_retrieval_timeout_seconds: int = 5


@lru_cache
def get_settings() -> Settings:
    return Settings()
