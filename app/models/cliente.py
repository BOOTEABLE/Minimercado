from sqlalchemy import Boolean, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.config.database import Base

CONSUMIDOR_FINAL_IDENTIFICACION = "9999999999"


class Cliente(Base):
    __tablename__ = "clientes"

    id_cliente: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    identificacion: Mapped[str] = mapped_column(String(13), unique=True, nullable=False, index=True)
    nombres: Mapped[str] = mapped_column(String(120), nullable=False)
    consumidor_final: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)