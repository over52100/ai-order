from pathlib import Path

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

# 始终从「项目根目录」（与 app.py 同级）加载 .env，避免在 PyCharm 里工作目录不是项目根时读不到配置。
_PROJECT_ROOT = Path(__file__).resolve().parent.parent


class Settings(BaseSettings):
    ali_api_key: str = Field(
        default="",
        description="DashScope 兼容 OpenAI 的 API Key；请在项目根目录 .env 中设置 ALI_API_KEY",
    )
    ali_base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    ali_chat_model: str = "qwen-plus"
    vector_db_dir: str = "./data/chroma_db"
    menu_file: str = "./data/menu.json"
    order_file: str = "./data/orders.json"

    model_config = SettingsConfigDict(
        env_file=_PROJECT_ROOT / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @model_validator(mode="after")
    def resolve_relative_paths(self) -> "Settings":
        """相对路径相对项目根解析，避免运行工作目录不是项目根时读错/写错 data。"""
        for name in ("vector_db_dir", "menu_file", "order_file"):
            val = getattr(self, name)
            if not val:
                continue
            p = Path(val)
            if not p.is_absolute():
                setattr(self, name, str((_PROJECT_ROOT / p).resolve()))
        return self


settings = Settings()


def require_ali_api_key(what: str = "该功能") -> None:
    """在真正调用 DashScope 前检查 Key，避免无意义的网络报错。"""
    if not settings.ali_api_key or not settings.ali_api_key.strip():
        raise ValueError(
            f"{what}需要配置 ALI_API_KEY：请在项目根目录（与 app.py 同级）创建 .env，"
            "可复制 .env.example 后填入阿里云 DashScope 的 API Key。"
        )
