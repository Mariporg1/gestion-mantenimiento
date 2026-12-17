"""Datos que acepta la API. Pydantic rechaza con un 422 lo que no cumpla estas reglas."""

from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints, field_validator

TextoObligatorio = Annotated[str, StringConstraints(min_length=1)]
CodigoMaquina = Annotated[str, StringConstraints(min_length=1, to_upper=True)]

TipoMaquina = Literal["Prensa", "CNC", "Inyectora", "Compresor", "Otro"]
Criticidad = Literal["Alta", "Media", "Baja"]
EstadoMaquina = Literal["Operativa", "En avería", "Fuera de servicio", "De baja"]
# "En avería" lo ponen las averías y "De baja" tiene su propia acción.
EstadoMaquinaEditable = Literal["Operativa", "Fuera de servicio"]


class EsquemaBase(BaseModel):
    # Quita los espacios sobrantes, así un texto con solo espacios cuenta como vacío.
    model_config = ConfigDict(str_strip_whitespace=True)


class MaquinaEntrada(EsquemaBase):
    codigo: CodigoMaquina
    nombre: TextoObligatorio
    tipo: TipoMaquina
    fabricante: str | None = None
    modelo: str | None = None
    numero_serie: str | None = None
    ubicacion: str | None = None
    fecha_puesta_en_marcha: date | None = None
    criticidad: Criticidad = "Media"
    # Si no se envía: "Operativa" al crear y sin cambios al editar.
    estado: EstadoMaquinaEditable | None = None

    @field_validator("fecha_puesta_en_marcha")
    @classmethod
    def fecha_no_futura(cls, fecha):
        if fecha and fecha > date.today():
            raise ValueError("La fecha de puesta en marcha no puede ser futura")
        return fecha

RolPersona = Literal["Técnico", "Operario", "Responsable"]
Especialidad = Literal["Mecánica", "Eléctrica", "Electrónica", "Hidráulica", "Neumática"]


class PersonaEntrada(EsquemaBase):
    nombre: TextoObligatorio
    apellidos: TextoObligatorio
    rol: RolPersona
    especialidad: Especialidad | None = None
    email: EmailStr | None = None
    telefono: str | None = None
    coste_hora: float | None = Field(default=None, ge=0)
