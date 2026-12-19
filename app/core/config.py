from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    service_name: str = "Global GeoSpatial Engine"
    environment: str = "development"
    api_prefix: str = "/api/v1"
    default_country: str = "global"
    default_language: str = "en"
    log_level: str = "INFO"
    maintenance_token: str = ""

    model_config = SettingsConfigDict(
        env_prefix="GGE_",
        env_file=".env",
        extra="ignore",
    )


settings = Settings()
