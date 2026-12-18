from typing import Optional
from sqlalchemy.orm import Session

from app.models.configuracion_general import ConfiguracionGeneral


class ConfiguracionRepository:
    """Capa de acceso a datos para 'configuracion_general'."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def find_first(self) -> Optional[ConfiguracionGeneral]:
        return self.db.query(ConfiguracionGeneral).order_by(ConfiguracionGeneral.id_config.asc()).first()

    def save(self, config: ConfiguracionGeneral) -> ConfiguracionGeneral:
        self.db.add(config)
        self.db.commit()
        self.db.refresh(config)
        return config
