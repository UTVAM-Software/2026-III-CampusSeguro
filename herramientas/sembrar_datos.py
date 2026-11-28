"""
Deja la base con unos datos mínimos para poder trabajar.

    python herramientas/sembrar_datos.py

PARA QUÉ
    Una base recién migrada está vacía, y con todo vacío no se puede probar
    casi nada: no hay a quién asignar un reporte ni con quién llenar una
    lista. Esto pone lo justo para que las pantallas tengan algo que enseñar.

ESTO ES PARA DESARROLLO, Y NADA MÁS
    Los datos de aquí son de mentira y se nota: "prueba 1", "contenido". No
    sirven para enseñar el sistema como si estuviera en uso, ni para sacar
    cifras, ni para una demostración donde alguien pueda creer que son
    reportes reales de un campus.

    Si un día hay que enseñárselo a alguien, se enseña vacío y con sus huecos
    explicando qué va en cada sitio, o con datos que esa persona meta delante.

DE DÓNDE SALEN
    Son los que Lady tenía en su base el 14/10/2026, copiados tal cual. Se
    perdieron al rehacer la base para arreglar el cambio de modelo de cuenta,
    y quedan aquí para no volver a perderlos.

NO BORRA NADA
    Si ya existe algo con el mismo correo o el mismo nombre, lo deja como
    está. Se puede correr dos veces sin duplicar.
"""

import os
import sys
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings")

import django

django.setup()

from apps.campus.models import Campus, PuntoApoyo
from apps.comunicacion.models import Aviso, Notificacion
from apps.reportes.models import Reporte
from apps.usuarios.models import Usuario
from apps.viajes.models import UbicacionViaje, Viaje, ViajeAcompanante

#: La contraseña de las cuentas de prueba. Es de desarrollo y está escrita
#: aquí a propósito: así nadie tiene que adivinarla ni dictarla por chat. En
#: una base de verdad no existiría ninguna cuenta creada por un script.
# En produccion NO puede ser esta: esta escrita en un repositorio publico.
# Se pasa con la variable CLAVE_DEMO y el script se niega a correr contra
# PostgreSQL sin ella.
CLAVE_DE_PRUEBA = os.environ.get("CLAVE_DEMO", "campus-seguro-desarrollo")


def main():
    from django.db import connection

    if connection.vendor != "sqlite" and not os.environ.get("CLAVE_DEMO"):
        sys.exit(
            "Esta base no es la de desarrollo. Pon CLAVE_DEMO con una "
            "contrasena larga y privada antes de crear cuentas aqui: la de "
            "desarrollo esta publicada en el repositorio."
        )

    # El campus de este equipo, con sus coordenadas de verdad.
    #
    # Antes eran 15, 52 -relleno, en mitad del océano Índico-. Las de ahora
    # salen de buscar la dirección en Nominatim, el buscador de
    # OpenStreetMap. Las demás universidades de la zona se cargan aparte, con
    # herramientas/cargar_campus.py.
    campus, _ = Campus.objects.get_or_create(
        nombre=(
            "UTVAM – Universidad Tecnológica de la Zona Metropolitana "
            "del Valle de México"
        ),
        defaults={
            "direccion": (
                "Boulevard Miguel Hidalgo y Costilla 5, Los Héroes Tizayuca, "
                "Tizayuca, Hidalgo, C.P. 43816"
            ),
            "latitud": Decimal("19.863700"),
            "longitud": Decimal("-98.982000"),
        },
    )

    lady = Usuario.objects.filter(correo="lady@gmail.com").first()
    if lady is None:
        lady = Usuario.objects.create_user(
            correo="lady@gmail.com", nombre="GUADALUPE", password=CLAVE_DE_PRUEBA,
            apellidos="SOLIS", telefono="7791092505", campus=campus,
        )

    alexis = Usuario.objects.filter(correo="alexis@gmail.com").first()
    if alexis is None:
        alexis = Usuario.objects.create_user(
            correo="alexis@gmail.com", nombre="CARABEO", password=CLAVE_DE_PRUEBA,
            apellidos="ALEXIS", telefono="1234567892", campus=campus,
            # La cuenta que administra el sistema: los campus y las cuentas.
            # Sin ella esas pantallas no se pueden abrir desde ningun sitio.
            rol="superadmin",
        )

    # Una cuenta por cada rol, para poder entrar con los cinco y ver que
    # ensena cada uno:
    #
    #   estudiante    lo normal
    #   admin         administra SU campus: panel, avisos, puntos de apoyo,
    #                 revisar reportes
    #   superadmin    ademas, el sistema: los campus y las cuentas
    #   externo       quien no es de la comunidad: consulta campus, puntos de
    #                 apoyo y avisos, y edita su ficha. Nada mas
    #   solo_lectura  ve el sistema ENTERO, de todos los campus, y no puede
    #                 agregar, modificar ni eliminar nada
    if not Usuario.objects.filter(correo="admin@gmail.com").exists():
        Usuario.objects.create_user(
            correo="admin@gmail.com", nombre="ADMINISTRACION",
            password=CLAVE_DE_PRUEBA, apellidos="DEL CAMPUS",
            campus=campus, rol="admin",
        )

    # Los dos perfiles que se revisan: el del visitante y el de auditoria.
    # Mismo campus y misma clave que las demas, para que entrar con cada una
    # sea solo cambiar el correo.
    for correo, nombre, apellidos, rol in [
        ("externo@gmail.com", "VISITANTE", "EXTERNO", "externo"),
        ("lectura@gmail.com", "AUDITORIA", "SOLO LECTURA", "solo_lectura"),
    ]:
        if not Usuario.objects.filter(correo=correo).exists():
            Usuario.objects.create_user(
                correo=correo, nombre=nombre, password=CLAVE_DE_PRUEBA,
                apellidos=apellidos, campus=campus, rol=rol,
            )

    reporte, _ = Reporte.objects.get_or_create(
        usuario=lady, campus=campus, tipo="situacion",
        defaults={
            "descripcion": "Situacion registrada en el estacionamiento.",
            "latitud": Decimal("19.864600"),
            "longitud": Decimal("-98.981200"),
        },
    )

    viaje, nuevo = Viaje.objects.get_or_create(
        usuario=lady, origen="tizayuca", destino="veracruz",
    )
    if nuevo:
        # Invita a alexis, no a lady: el viaje es de lady, y nadie se
        # acompana a si mismo -el formulario ya no lo deja-.
        ViajeAcompanante.objects.create(viaje=viaje, acompanante=alexis)
        # La ultima posicion del viaje, saliendo del campus. Estaba en
        # 50, 20 -que cae en Polonia-: el mapa del viaje no ensenaba nada
        # que tuviera sentido.
        UbicacionViaje.objects.create(
            viaje=viaje,
            latitud=Decimal("19.864200"),
            longitud=Decimal("-98.979500"),
        )

    # La fecha va contada desde hoy y no escrita a mano. Estaba fija en
    # octubre de 2026: al mes siguiente el aviso ya habia caducado, la
    # pantalla de inicio dejaba de ensenarlo -un aviso vencido es informacion
    # falsa- y parecia que el sembrado no hacia nada.
    Aviso.objects.get_or_create(
        campus=campus, titulo="Obras en el acceso norte",
        defaults={
            "contenido": (
                "El acceso norte esta cerrado por obras. Usa la entrada "
                "principal del boulevard."
            ),
            "autor": lady,
            "fecha_expiracion": date.today() + timedelta(days=30),
        },
    )

    # Puntos de apoyo de DEMOSTRACION.
    #
    # NO SON LOS DE NINGUN CAMPUS DE VERDAD
    #     Decir "aqui hay una enfermeria" es decirle a alguien que a las diez
    #     de la noche puede caminar hasta ahi y encontrar a una persona. Los
    #     de un campus real los registra quien lo administra, desde la app y
    #     con el mapa, porque es quien sabe donde estan.
    #
    #     Estos existen para que las pantallas no se vean vacias al probar, y
    #     se van con `db.sqlite3`, que no se sube al repositorio.
    for nombre, tipo, horario, lat, lng in [
        ("Caseta de demostracion", "caseta",
         "Lunes a viernes 7:00 a 21:00", "19.864100", "-98.981800"),
        ("Enfermeria de demostracion", "enfermeria",
         "Lunes a viernes 8:00 a 16:00", "19.863400", "-98.982400"),
        ("Modulo de demostracion", "modulo",
         "", "19.863900", "-98.981200"),
    ]:
        PuntoApoyo.objects.get_or_create(
            campus=campus, nombre=nombre,
            defaults={
                "tipo": tipo,
                "horario": horario,
                "descripcion": "Punto de ejemplo, para ver las pantallas con contenido.",
                "latitud": Decimal(lat),
                "longitud": Decimal(lng),
            },
        )

    Notificacion.objects.get_or_create(
        usuario=alexis, titulo="prueba 1", defaults={"mensaje": "contenido"},
    )
    Notificacion.objects.get_or_create(
        usuario=alexis,
        titulo=f"Nuevo reporte: {reporte}",
        defaults={"mensaje": f"Situacion registrada en {campus}. ¿La puedes confirmar?"},
    )

    print(
        f"Listo.  campus: {Campus.objects.count()}  "
        f"cuentas: {Usuario.objects.count()}  "
        f"reportes: {Reporte.objects.count()}  "
        f"viajes: {Viaje.objects.count()}  "
        f"avisos: {Aviso.objects.count()}  "
        f"notificaciones: {Notificacion.objects.count()}"
    )
    print("La contraseña de las cuentas está en CLAVE_DE_PRUEBA, arriba en este archivo.")


if __name__ == "__main__":
    main()
