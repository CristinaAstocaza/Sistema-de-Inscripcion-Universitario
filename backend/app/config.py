from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    # Base de datos
    database_url: str = "postgresql://postgres:adminUTP@localhost:5432/inscripcion_admin"

    # JWT
    secret_key: str = "super_secret_key_inscripcion_unica_2026_backend"
    algorithm: str = "HS256"
    access_token_expire_minutes: int = 480

    # Archivos
    uploads_dir: str = "./uploads"

    # CORS
    frontend_url: str = "http://localhost:5173"

    # Cloudinary Config
    cloudinary_cloud_name: str
    cloudinary_api_key: str
    cloudinary_api_secret: str
    
    # Google Generative AI
    google_api_key: str

    # Correo Electrónico SMTP
    smtp_server: str = "smtp.gmail.com"
    smtp_port: int = 587
    smtp_username: str = ""
    smtp_password: str = ""

    class Config:
        env_file = ".env"


@lru_cache()
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
