from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "API REST — Sistema de Gestión de Minimercado (Grupo 03)"
    app_version: str = "1.0.0"
    database_url: str = "sqlite:///./minimercado.db"
    jwt_secret: str = "MinimercadoGrupo03UPS2026ClaveSecretaMuySeguraParaJWT256Bits!"
    jwt_algorithm: str = "HS256"
    jwt_expiration_minutes: int = 15
    max_login_attempts: int = 3

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


settings = Settings()
