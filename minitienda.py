"""MiniTienda | Proyecto integrador de Bases de Datos II (UDAX)."""

from getpass import getpass

import mysql.connector
from mysql.connector import Error

MAX_INT = 2_147_483_647
INDICE_NOMBRE = "idx_productos_nombre"
BUSQUEDA = (
    "SELECT id, nombre, precio, stock FROM productos "
    "WHERE nombre = %s"
)


def conectar():
    """Conecta con la cuenta limitada; no guarda la contraseña en el código."""
    return mysql.connector.connect(
        host="localhost",
        port=3306,
        user="minitienda_app",
        password=getpass("Contraseña de MySQL (minitienda_app): "),
        database="minitienda",
        autocommit=True,
        connection_timeout=10,
        charset="utf8mb4",
    )


def consultar(conexion, sql, parametros=()):
    """Ejecuta una consulta parametrizada y devuelve filas como diccionarios."""
    with conexion.cursor(dictionary=True, buffered=True) as cursor:
        cursor.execute(sql, parametros)
        return cursor.fetchall()


def imprimir_tabla(filas):
    """Muestra resultados tabulares, adaptando el ancho a cada columna."""
    if not filas:
        print("No se encontraron registros.")
        return
    columnas = list(filas[0])
    valores = [[str(fila[c]) if fila[c] is not None else "NULL"
                for c in columnas] for fila in filas]
    anchos = [max(len(c), *(len(f[i]) for f in valores))
              for i, c in enumerate(columnas)]
    formato = " | ".join(f"{{:<{ancho}}}" for ancho in anchos)
    print(formato.format(*columnas))
    print("-+-".join("-" * ancho for ancho in anchos))
    for fila in valores:
        print(formato.format(*fila))


def leer_entero(mensaje):
    """Valida los enteros positivos según el rango INT de MySQL."""
    try:
        numero = int(input(mensaje).strip())
    except ValueError as error:
        raise ValueError("Introduce un número entero positivo.") from error
    if not 1 <= numero <= MAX_INT:
        raise ValueError(f"El valor debe estar entre 1 y {MAX_INT}.")
    return numero


def leer_nombre():
    nombre = input("Nombre exacto del producto (ej. Cuaderno): ").strip()
    if not nombre or len(nombre) > 120:
        raise ValueError("El nombre debe contener entre 1 y 120 caracteres.")
    return nombre


def ver_productos(conexion):
    filas = consultar(conexion,
                     "SELECT id, nombre, precio, stock FROM productos ORDER BY id")
    imprimir_tabla(filas)


def buscar_producto(conexion):
    nombre = leer_nombre()
    imprimir_tabla(consultar(conexion, BUSQUEDA, (nombre,)))


def registrar_venta(conexion):
    """Registra la venta y el descuento de stock como una sola transacción."""
    producto_id = leer_entero("ID del producto: ")
    cantidad = leer_entero("Cantidad: ")
    try:
        conexion.start_transaction()
        with conexion.cursor(buffered=True) as cursor:
            cursor.callproc("registrar_venta", (producto_id, cantidad))
        conexion.commit()
    except Error as error:
        try:
            conexion.rollback()
            print(f"Error al registrar la venta: {error.msg}")
            print("Se solicitó rollback. Verifica el historial si se perdió la conexión.")
        except Error as rollback_error:
            print(f"Error de venta: {error.msg}")
            print(f"No fue posible confirmar el rollback: {rollback_error.msg}")
            print("Verifica el historial antes de repetir la operación.")
        return
    print("Venta registrada correctamente. Stock actualizado (COMMIT).")


def ver_historial(conexion):
    filas = consultar(conexion, """
        SELECT v.id, p.nombre AS producto, v.cantidad, v.fecha
        FROM ventas AS v
        INNER JOIN productos AS p ON p.id = v.producto_id
        ORDER BY v.fecha DESC, v.id DESC
    """)
    imprimir_tabla(filas)


def mostrar_explain(conexion):
    """Muestra el plan real; si el optimizador no elige el índice, lo compara."""
    nombre = leer_nombre()
    plan = consultar(conexion, "EXPLAIN " + BUSQUEDA, (nombre,))
    print("\nPlan elegido por MySQL (sin forzar índice):")
    imprimir_tabla(plan)
    print("possible_keys: índices candidatos; key: índice elegido;")
    print("type: método de acceso; rows: filas estimadas.")
    if any(fila.get("key") == INDICE_NOMBRE for fila in plan):
        print(f"MySQL eligió el índice {INDICE_NOMBRE}.")
    else:
        print("El optimizador no eligió el índice de nombre en este plan.")
        print("En tablas pequeñas puede preferir un recorrido completo.")
        # El nombre del índice es una constante interna, no una entrada del usuario.
        sql_forzado = (
            "EXPLAIN SELECT id, nombre, precio, stock FROM productos "
            f"FORCE INDEX ({INDICE_NOMBRE}) WHERE nombre = %s"
        )
        print("\nPlan comparativo con FORCE INDEX:")
        plan_forzado = consultar(conexion, sql_forzado, (nombre,))
        imprimir_tabla(plan_forzado)
        if any(fila.get("key") == INDICE_NOMBRE for fila in plan_forzado):
            print(f"El plan forzado utiliza {INDICE_NOMBRE}.")
        else:
            print("El plan forzado tampoco muestra el índice esperado.")
        print("FORCE INDEX es solo una demostración; no prueba mayor velocidad.")


def menu(conexion):
    opciones = {
        "1": ver_productos,
        "2": buscar_producto,
        "3": registrar_venta,
        "4": ver_historial,
        "5": mostrar_explain,
    }
    while True:
        print("\n========== MINITIENDA ==========")
        print("1. Ver todos los productos")
        print("2. Buscar producto por nombre")
        print("3. Registrar una venta")
        print("4. Ver historial de ventas")
        print("5. Ver EXPLAIN de una consulta")
        print("6. Salir")
        opcion = input("Selecciona una opción: ").strip()
        if opcion == "6":
            print("Gracias por utilizar MiniTienda.")
            break
        accion = opciones.get(opcion)
        if accion is None:
            print("Opción no válida. Selecciona del 1 al 6.")
            continue
        try:
            accion(conexion)
        except ValueError as error:
            print(f"Entrada no válida: {error}")
        except Error as error:
            print(f"Error de MySQL: {error.msg}")


def main():
    conexion = None
    try:
        conexion = conectar()
        print("Conexión con MiniTienda establecida.")
        menu(conexion)
    except Error as error:
        print(f"No fue posible iniciar MiniTienda: {error.msg}")
        print("Verifica el servidor, el usuario, la contraseña y la instalación SQL.")
    except (KeyboardInterrupt, EOFError):
        print("\nPrograma finalizado por el usuario.")
    finally:
        if conexion is not None:
            conexion.close()


if __name__ == "__main__":
    main()
