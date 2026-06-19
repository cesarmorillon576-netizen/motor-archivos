from typing import Optional
from sqlmodel import SQLModel, Field
from typing import Any

_SCHEMA = {"schema": "catalogos"}


class EntidadFederativa(SQLModel, table=True):
    __tablename__: Any = "cat_entidades_federativas"
    __table_args__ = _SCHEMA

    catalog_key: int = Field(primary_key=True)
    entidad_federativa: str
    abreviatura: str


class Municipio(SQLModel, table=True):
    __tablename__: Any = "cat_municipios"
    __table_args__ = _SCHEMA

    catalog_key: int = Field(primary_key=True)
    efe_key: int = Field(index=True)
    municipio: str


class Localidad(SQLModel, table=True):
    __tablename__: Any = "cat_localidades"
    __table_args__ = _SCHEMA

    catalog_key: int = Field(primary_key=True)
    municipio_key: Optional[int] = Field(default=None, index=True)
    localidad: Optional[str] = Field(default=None)


class CodigoPostal(SQLModel, table=True):
    __tablename__: Any = "codigos_postales"
    __table_args__ = _SCHEMA

    catalog_key: int = Field(primary_key=True)
    codigo_postal: str = Field(index=True, max_length=6)
    asentamiento: str
    municipio: str
    estado: str
    codigo_estado: int = Field(index=True)
    codigo_municipio: int = Field(index=True)


class CLUES(SQLModel, table=True):
    __tablename__: Any = "cat_establecimientos_clues"
    __table_args__ = _SCHEMA

    clues: str = Field(primary_key=True, max_length=13)

    efe_key: Optional[int] = Field(default=None, index=True)
    municipio_cveg: Optional[int] = Field(default=None, index=True)
    localidad_key: Optional[int] = Field(default=None, index=True)
    codigo_postal_key: Optional[int] = Field(default=None, index=True)

    estatus_operacion: Optional[str] = Field(default=None)
    nivel_atencion: Optional[str] = Field(default=None)
