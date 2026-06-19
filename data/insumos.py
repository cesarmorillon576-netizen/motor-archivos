from typing import Optional
from sqlmodel import SQLModel, Field

class Medicamento(SQLModel, table=True):
    __tablename__ = "cat_medicamentos"
    __table_args__ = {"schema": "catalogos"}
    catalog_key: str = Field(primary_key=True)
    grupo: Optional[str] = Field(default=None)
    insumo: Optional[str] = Field(default=None)

