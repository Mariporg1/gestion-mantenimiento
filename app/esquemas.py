"""Datos que acepta la API. Pydantic rechaza con un 422 lo que no cumpla estas reglas."""

from datetime import date, datetime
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


TipoFallo = Literal[
    "Mecánico", "Eléctrico", "Electrónico", "Hidráulico", "Neumático", "Software", "Otro"
]
Prioridad = Literal["Urgente", "Alta", "Media", "Baja"]
EstadoAveria = Literal["Abierta", "Asignada", "En curso", "Resuelta", "Cerrada"]
TipoSolucion = Literal["Reparación definitiva", "Provisional", "Sustitución", "Ajuste"]


class AveriaEntrada(EsquemaBase):
    maquina_id: int
    reportada_por_id: int
    fecha_deteccion: datetime
    titulo: TextoObligatorio
    sintoma: TextoObligatorio
    tipo_fallo: TipoFallo
    prioridad: Prioridad
    maquina_parada: bool = False
    # Avería anterior de la misma máquina, si se trata de un fallo que se repite.
    averia_relacionada_id: int | None = None

    @field_validator("fecha_deteccion")
    @classmethod
    def revisar_fecha(cls, fecha):
        # Si la fecha trae zona horaria, se pasa a la hora local, que es la que se guarda.
        if fecha.tzinfo:
            fecha = fecha.astimezone().replace(tzinfo=None)
        if fecha > datetime.now():
            raise ValueError("La fecha de detección no puede ser futura")
        return fecha.replace(microsecond=0)


class CorreccionAveria(EsquemaBase):
    """Datos de la detección que se pueden corregir si se apuntaron mal."""

    titulo: TextoObligatorio
    sintoma: TextoObligatorio
    tipo_fallo: TipoFallo
    prioridad: Prioridad
    maquina_parada: bool
    averia_relacionada_id: int | None = None


class AsignacionEntrada(EsquemaBase):
    tecnico_id: int


class RepuestoEntrada(EsquemaBase):
    referencia: TextoObligatorio
    cantidad: int = Field(gt=0)
    # Precio de cada unidad, en euros. Opcional.
    precio_unitario: float | None = Field(default=None, ge=0)


class ResolucionEntrada(EsquemaBase):
    causa_raiz: TextoObligatorio
    solucion: TextoObligatorio
    tipo_solucion: TipoSolucion | None = None
    recomendacion_preventiva: str | None = None
    repuestos: list[RepuestoEntrada] = []


class ValidacionEntrada(EsquemaBase):
    """Responsable que cierra la avería o la devuelve al técnico."""

    responsable_id: int


class ImputacionEntrada(EsquemaBase):
    tecnico_id: int
    fecha: date
    horas: float = Field(gt=0, le=24)
    descripcion: TextoObligatorio

    @field_validator("horas")
    @classmethod
    def en_tramos_de_cuarto_de_hora(cls, horas):
        # 1,25 h son 5 cuartos de hora: al multiplicar por 4 tiene que salir un número entero.
        if horas * 4 != round(horas * 4):
            raise ValueError("Las horas van en tramos de 0,25 h")
        return horas

    @field_validator("fecha")
    @classmethod
    def fecha_no_futura(cls, fecha):
        if fecha > date.today():
            raise ValueError("No se pueden imputar horas en una fecha futura")
        return fecha
