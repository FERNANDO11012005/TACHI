import sqlite3
from datetime import datetime

DB_PATH = "tamales_inventario.db"
conexion = sqlite3.connect(DB_PATH)
cursor = conexion.cursor()


def init_db():
    cursor.execute('''
    CREATE TABLE IF NOT EXISTS productos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nombre TEXT NOT NULL UNIQUE,
        unidad TEXT NOT NULL,
        detalle TEXT
    )
    ''')

    cursor.execute('''
    CREATE TABLE IF NOT EXISTS movimientos (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        producto_id INTEGER NOT NULL,
        tipo TEXT NOT NULL CHECK(tipo IN ('entrada','salida')),
        cantidad REAL NOT NULL,
        fecha TEXT NOT NULL,
        nota TEXT,
        FOREIGN KEY(producto_id) REFERENCES productos(id)
    )
    ''')

    conexion.commit()


def crear_insumos_default():
    cursor.execute("SELECT COUNT(*) FROM productos")
    if cursor.fetchone()[0] > 0:
        return

    insumos = [
        ("Masa de maíz", "kg", "Base para preparar tamales"),
        ("Hojas de bijao", "unidad", "Envuelve los tamales"),
        ("Carne", "kg", "Relleno de tamales"),
        ("Queso", "kg", "Relleno o complemento"),
        ("Aceite", "L", "Para cocinar y sazonar"),
        ("Aji", "g", "Condimento para el relleno")
    ]

    cursor.executemany(
        "INSERT OR IGNORE INTO productos (nombre, unidad, detalle) VALUES (?, ?, ?)",
        insumos
    )
    conexion.commit()


def agregar_producto():
    nombre = input("Nombre del ingrediente/producto: ").strip()
    if not nombre:
        print("Nombre obligatorio.")
        return

    unidad = input("Unidad (kg, L, g, unidad, paquete): ").strip() or "unidad"
    detalle = input("Detalle o uso (opcional): ").strip()

    try:
        cursor.execute(
            "INSERT INTO productos (nombre, unidad, detalle) VALUES (?, ?, ?)",
            (nombre, unidad, detalle)
        )
        conexion.commit()
        print(f"Ingrediente '{nombre}' agregado.")
    except sqlite3.IntegrityError:
        print("Ese producto ya existe.")


def listar_productos():
    cursor.execute("SELECT id, nombre, unidad, detalle FROM productos ORDER BY nombre")
    filas = cursor.fetchall()
    if not filas:
        print("No hay ingredientes registrados.")
        return []

    print("\nID | Ingrediente | Unidad | Detalle | Stock")
    print("---+-------------+--------+--------------------------+--------")
    for pid, nombre, unidad, detalle in filas:
        stock = calcular_stock(pid)
        print(f"{pid:2d} | {nombre:15} | {unidad:6} | {detalle:24} | {stock:6.2f}")
    return filas


def obtener_producto_por_id(producto_id):
    cursor.execute("SELECT id, nombre, unidad FROM productos WHERE id=?", (producto_id,))
    return cursor.fetchone()


def calcular_stock(producto_id):
    cursor.execute("SELECT SUM(cantidad) FROM movimientos WHERE producto_id=? AND tipo='entrada'", (producto_id,))
    entradas = cursor.fetchone()[0] or 0

    cursor.execute("SELECT SUM(cantidad) FROM movimientos WHERE producto_id=? AND tipo='salida'", (producto_id,))
    salidas = cursor.fetchone()[0] or 0

    return entradas - salidas


def registrar_movimiento(tipo):
    filas = listar_productos()
    if not filas:
        return

    try:
        producto_id = int(input("ID del producto: ").strip())
    except ValueError:
        print("ID inválido.")
        return

    producto = obtener_producto_por_id(producto_id)
    if not producto:
        print("No existe un ingrediente con ese ID.")
        return

    try:
        cantidad = float(input("Cantidad: ").strip())
    except ValueError:
        print("Cantidad inválida.")
        return

    if cantidad <= 0:
        print("La cantidad debe ser mayor a 0.")
        return

    if tipo == "salida":
        actual = calcular_stock(producto_id)
        if cantidad > actual:
            print(f"Stock insuficiente. Stock disponible: {actual:.2f}")
            return

    nota = input("Nota u observación (opcional): ").strip()
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    cursor.execute(
        "INSERT INTO movimientos (producto_id, tipo, cantidad, fecha, nota) VALUES (?, ?, ?, ?, ?)",
        (producto_id, tipo, cantidad, fecha, nota)
    )
    conexion.commit()
    nombre = producto[1]
    accion = "Entrada" if tipo == "entrada" else "Salida"
    print(f"{accion} registrada para '{nombre}' ({cantidad} {producto[2]}).")


def ver_historial():
    listar_productos()
    try:
        producto_id = int(input("Ver historial de qué ID de producto: ").strip())
    except ValueError:
        print("ID inválido.")
        return

    producto = obtener_producto_por_id(producto_id)
    if not producto:
        print("Producto no encontrado.")
        return

    cursor.execute(
        "SELECT tipo, cantidad, fecha, nota FROM movimientos WHERE producto_id=? ORDER BY fecha DESC",
        (producto_id,)
    )
    movimientos = cursor.fetchall()
    if not movimientos:
        print("No hay movimientos registrados para este producto.")
        return

    print(f"\nHistorial de {producto[1]}:")
    print("Tipo | Cantidad | Fecha | Nota")
    print("-----+----------+---------------------+--------------------")
    for tipo, cantidad, fecha, nota in movimientos:
        print(f"{tipo:6} | {cantidad:8.2f} | {fecha} | {nota}")


def mostrar_menu():
    print("\n--- INVENTARIO DE INSUMOS PARA TAMALES ---")
    print("1. Agregar ingrediente")
    print("2. Registrar entrada")
    print("3. Registrar salida")
    print("4. Ver ingredientes y stock")
    print("5. Ver historial de un ingrediente")
    print("6. Salir")


def main():
    init_db()
    crear_insumos_default()

    while True:
        mostrar_menu()
        opcion = input("Elige una opción: ").strip()

        if opcion == "1":
            agregar_producto()
        elif opcion == "2":
            registrar_movimiento("entrada")
        elif opcion == "3":
            registrar_movimiento("salida")
        elif opcion == "4":
            listar_productos()
        elif opcion == "5":
            ver_historial()
        elif opcion == "6":
            print("Saliendo...")
            break
        else:
            print("Opción inválida. Intenta de nuevo.")

    conexion.close()


if __name__ == "__main__":
    main()