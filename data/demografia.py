from typing import Optional
from sqlmodel import SQLModel, Field
from typing import Any

_SCHEMA = {"schema": "catalogos"}


class LenguaIndigena(SQLModel, table=True):
    __tablename__: Any = "lenguas_indigenas"
    __table_args__ = _SCHEMA

    catalog_key: str = Field(primary_key=True)
    clave_familia: str = Field(index=True)
    familia: Optional[str] = Field(default=None)
    clave_grupo: str = Field(index=True)
    grupo: str
    lengua_indigena: str


class Religion(SQLModel, table=True):
    __tablename__: Any = "religiones"
    __table_args__ = _SCHEMA

    catalog_key: str = Field(primary_key=True)
    clave_credo: Optional[str] = Field(default=None, index=True)
    clave_grupo: Optional[str] = Field(default=None, index=True)
    clave_denominacion: Optional[str] = Field(default=None)
    denominacion: Optional[str] = Field(default=None)
    religion: Optional[str] = Field(default=None)


class Formacion(SQLModel, table=True):
    __tablename__: Any = "formaciones"
    __table_args__ = _SCHEMA

    catalog_key: str = Field(primary_key=True)
    formacion_academica: Optional[str] = Field(default=None)
    agrupacion: Optional[str] = Field(default=None)


class Nacionalidad(SQLModel, table=True):
    __tablename__: Any = "nacionalidades"
    __table_args__ = _SCHEMA

    catalog_key: str = Field(primary_key=True)
    pais: str
    clave_nacionalidad: str
