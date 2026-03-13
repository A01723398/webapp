from models import Alerta


def create_alert(db, tipo_alerta, id_osc, id_donante, id_transaccion, mensaje, nivel="warning"):
    alerta = Alerta(
        tipo_alerta=tipo_alerta,
        id_osc=id_osc,
        id_donante=id_donante,
        id_transaccion=id_transaccion,
        mensaje=mensaje,
        nivel=nivel,
    )
    db.add(alerta)
    db.flush()
    return alerta