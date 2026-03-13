from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Boolean, Date, DateTime, Text,
    ForeignKey, UniqueConstraint, Numeric, Index
)
from sqlalchemy.orm import relationship
from database import Base

# =========================
# CATÁLOGOS / DIMENSIONES
# =========================

class EntidadFederativa(Base):
    __tablename__ = "entidad_federativa"

    entidad_federativa_id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(100), nullable=False, unique=True)

    cps = relationship("CP", back_populates="entidad_federativa")


class Colonia(Base):
    __tablename__ = "colonia"

    colonia_id = Column(Integer, primary_key=True, autoincrement=True)
    nombre = Column(String(150), nullable=False, unique=True)

    cps = relationship("CP", back_populates="colonia")


class SituacionContribuyente(Base):
    __tablename__ = "situacion_contribuyente"

    situacion_contribuyente_id = Column(Integer, primary_key=True, autoincrement=True)
    nombre_situacion_contribuyente = Column(String(80), nullable=False, unique=True)

    contribuyentes = relationship("SatContribuyente", back_populates="situacion")


class CP(Base):
    __tablename__ = "cp"

    cp = Column(String(5), primary_key=True)

    entidad_federativa_id = Column(
        Integer,
        ForeignKey("entidad_federativa.entidad_federativa_id", onupdate="CASCADE"),
        nullable=False,
        index=True
    )

    colonia_id = Column(
        Integer,
        ForeignKey("colonia.colonia_id", onupdate="CASCADE"),
        nullable=False,
        index=True
    )

    entidad_federativa = relationship("EntidadFederativa", back_populates="cps")
    colonia = relationship("Colonia", back_populates="cps")
    contribuyentes = relationship("SatContribuyente", back_populates="cp_rel")


class DimFormaPago(Base):
    __tablename__ = "dim_forma_pago"

    id_forma_pago = Column(Integer, primary_key=True, autoincrement=True)
    clave_sat = Column(String(10), nullable=False, unique=True, index=True)
    descripcion = Column(String(100), nullable=False)

    transacciones = relationship("Transaccion", back_populates="forma_pago")


class DimDocumento(Base):
    __tablename__ = "dim_documento"

    id_documento = Column(Integer, primary_key=True, autoincrement=True)
    nombre_documento = Column(String(100), nullable=False, unique=True)

    documentos = relationship("DocumentoArchivo", back_populates="tipo_documento")


# =========================
# TABLA PRINCIPAL SAT
# =========================

class SatContribuyente(Base):
    __tablename__ = "sat_contribuyente"

    sat_id = Column(Integer, primary_key=True, autoincrement=True)

    is_osc = Column(Boolean, nullable=False, default=False)

    rfc = Column(String(13), nullable=False, unique=True, index=True)
    razon_social = Column(String(255), nullable=False, index=True)

    fecha_constitucion = Column(Date, nullable=True)
    fecha_inicio_operaciones = Column(Date, nullable=True)
    fecha_ultimo_cambio_de_situacion = Column(Date, nullable=True)
    fecha_alta = Column(Date, nullable=True)

    situacion_contribuyente_id = Column(
        Integer,
        ForeignKey("situacion_contribuyente.situacion_contribuyente_id", onupdate="CASCADE"),
        nullable=True,
        index=True
    )

    cp = Column(
        String(5),
        ForeignKey("cp.cp", onupdate="CASCADE"),
        nullable=True,
        index=True
    )

    tipo_vialidad = Column(String(60), nullable=True)
    nombre_vialidad = Column(String(255), nullable=True)
    numero_ext = Column(String(20), nullable=True)
    numero_int = Column(String(20), nullable=True)

    correo = Column(String(255), nullable=True, index=True)

    regimen = Column(String(255), nullable=True)
    regimen_capital = Column(String(50), nullable=True)

    situacion = relationship("SituacionContribuyente", back_populates="contribuyentes")
    cp_rel = relationship("CP", back_populates="contribuyentes")

    usuarios = relationship("Usuario", back_populates="sat_contribuyente")

    transacciones_como_osc = relationship(
        "Transaccion",
        foreign_keys="Transaccion.id_osc",
        back_populates="osc"
    )

    transacciones_como_donante = relationship(
        "Transaccion",
        foreign_keys="Transaccion.id_donante",
        back_populates="donante"
    )

    registros_como_osc = relationship(
        "RegistroDonante",
        foreign_keys="RegistroDonante.id_osc",
        back_populates="osc"
    )

    registros_como_donante = relationship(
        "RegistroDonante",
        foreign_keys="RegistroDonante.id_donante",
        back_populates="donante"
    )

    documentos = relationship("DocumentoArchivo", back_populates="contribuyente")

    alertas_como_osc = relationship(
        "Alerta",
        foreign_keys="Alerta.id_osc",
        back_populates="osc"
    )

    alertas_como_donante = relationship(
        "Alerta",
        foreign_keys="Alerta.id_donante",
        back_populates="donante"
    )

    __table_args__ = (
        Index("idx_sat_contribuyente_cp_situacion", "cp", "situacion_contribuyente_id"),
    )


# =========================
# USUARIOS
# =========================

class Usuario(Base):
    __tablename__ = "usuarios"

    id_usuario = Column(Integer, primary_key=True, autoincrement=True)
    sat_id = Column(Integer, ForeignKey("sat_contribuyente.sat_id", ondelete="SET NULL"), nullable=True, index=True)
    username = Column(String(80), nullable=False, unique=True, index=True)
    password_hash = Column(String(255), nullable=False)
    telegram_id = Column(String(50), nullable=True)
    is_admin = Column(Boolean, nullable=False, default=False)
    activo = Column(Boolean, nullable=False, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)

    sat_contribuyente = relationship("SatContribuyente", back_populates="usuarios")
    transacciones_creadas = relationship("Transaccion", back_populates="usuario_creador")


# =========================
# RELACIÓN OSC - DONANTE
# =========================

class RegistroDonante(Base):
    __tablename__ = "registro_donantes"

    id_registro = Column(Integer, primary_key=True, autoincrement=True)

    id_osc = Column(Integer, ForeignKey("sat_contribuyente.sat_id", ondelete="CASCADE"), nullable=False, index=True)
    id_donante = Column(Integer, ForeignKey("sat_contribuyente.sat_id", ondelete="CASCADE"), nullable=False, index=True)

    fecha_registro = Column(DateTime, default=datetime.utcnow, nullable=False)

    osc = relationship("SatContribuyente", foreign_keys=[id_osc], back_populates="registros_como_osc")
    donante = relationship("SatContribuyente", foreign_keys=[id_donante], back_populates="registros_como_donante")

    __table_args__ = (
        UniqueConstraint("id_osc", "id_donante", name="uq_registro_osc_donante"),
    )


# =========================
# DOCUMENTOS
# =========================

class DocumentoArchivo(Base):
    __tablename__ = "documentos"

    id = Column(Integer, primary_key=True, autoincrement=True)

    id_entidad = Column(Integer, ForeignKey("sat_contribuyente.sat_id", ondelete="CASCADE"), nullable=False, index=True)
    id_documento = Column(Integer, ForeignKey("dim_documento.id_documento"), nullable=False, index=True)

    url_ubicacion = Column(Text, nullable=False)

    fecha_subida = Column(DateTime, default=datetime.utcnow, nullable=False)

    contribuyente = relationship("SatContribuyente", back_populates="documentos")
    tipo_documento = relationship("DimDocumento", back_populates="documentos")


# =========================
# TRANSACCIONES
# =========================

class Transaccion(Base):
    __tablename__ = "transacciones"

    id_transaccion = Column(Integer, primary_key=True, autoincrement=True)
    id_osc = Column(Integer, ForeignKey("sat_contribuyente.sat_id", ondelete="CASCADE"), nullable=False, index=True)
    id_donante = Column(Integer, ForeignKey("sat_contribuyente.sat_id", ondelete="CASCADE"), nullable=False, index=True)
    fecha = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    monto = Column(Numeric(12, 2), nullable=False)
    moneda = Column(String(10), nullable=False, default="MXN")
    monto_mxn = Column(Numeric(12, 2), nullable=True)
    tipo_cambio = Column(Numeric(14, 6), nullable=True)
    id_forma_pago = Column(Integer, ForeignKey("dim_forma_pago.id_forma_pago"), nullable=True)
    concepto = Column(Text, nullable=True)
    requiere_ine = Column(Boolean, nullable=False, default=False)
    ine_cargado = Column(Boolean, nullable=False, default=False)
    created_by = Column(Integer, ForeignKey("usuarios.id_usuario", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    osc = relationship("SatContribuyente", foreign_keys=[id_osc], back_populates="transacciones_como_osc")
    donante = relationship("SatContribuyente", foreign_keys=[id_donante], back_populates="transacciones_como_donante")
    forma_pago = relationship("DimFormaPago", back_populates="transacciones")
    usuario_creador = relationship("Usuario", back_populates="transacciones_creadas")

    alertas = relationship("Alerta", back_populates="transaccion")


# =========================
# ALERTAS
# =========================

class Alerta(Base):
    __tablename__ = "alertas"

    id_alerta = Column(Integer, primary_key=True, autoincrement=True)
    tipo_alerta = Column(String(50), nullable=False, index=True)
    id_osc = Column(Integer, ForeignKey("sat_contribuyente.sat_id", ondelete="CASCADE"), nullable=True, index=True)
    id_donante = Column(Integer, ForeignKey("sat_contribuyente.sat_id", ondelete="CASCADE"), nullable=True, index=True)
    id_transaccion = Column(Integer, ForeignKey("transacciones.id_transaccion", ondelete="CASCADE"), nullable=True, index=True)
    mensaje = Column(Text, nullable=False)
    nivel = Column(String(20), nullable=False, default="warning")
    atendida = Column(Boolean, nullable=False, default=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    osc = relationship("SatContribuyente", foreign_keys=[id_osc], back_populates="alertas_como_osc")
    donante = relationship("SatContribuyente", foreign_keys=[id_donante], back_populates="alertas_como_donante")
    transaccion = relationship("Transaccion", back_populates="alertas")


# =========================
# SEEDS / CATÁLOGOS
# =========================

def seed_catalogs(session):
    formas_pago = [
        ("1", "Efectivo"),
        ("2", "Cheque nominativo"),
        ("3", "Transferencia electrónica de fondos"),
        ("4", "Tarjeta de crédito"),
        ("5", "Monedero electrónico"),
        ("6", "Dinero electrónico"),
        ("8", "Vales de despensa"),
        ("12", "Dación en pago"),
        ("13", "Pago por subrogación"),
        ("14", "Pago por consignación"),
        ("15", "Condonación"),
        ("17", "Compensación"),
        ("23", "Novación"),
        ("24", "Confusión"),
        ("25", "Remisión de deuda"),
        ("26", "Prescripción o caducidad"),
        ("27", "A satisfacción del acreedor"),
        ("28", "Tarjeta de débito"),
        ("29", "Tarjeta de servicios"),
        ("30", "Aplicación de anticipos"),
        ("31", "Intermediario pagos"),
        ("99", "Por definir"),
    ]

    for clave, descripcion in formas_pago:
        exists = session.query(DimFormaPago).filter_by(clave_sat=clave).first()
        if not exists:
            session.add(DimFormaPago(clave_sat=clave, descripcion=descripcion))

    tipos_documento = [
        "CURP",
        "CONSTANCIA_FISCAL",
        "QR_SAT",
        "INE",
        "PASAPORTE",
        "ACTA_CONSTITUTIVA",
        "COMPROBANTE_DOMICILIO",
    ]

    for nombre in tipos_documento:
        exists = session.query(DimDocumento).filter_by(nombre_documento=nombre).first()
        if not exists:
            session.add(DimDocumento(nombre_documento=nombre))