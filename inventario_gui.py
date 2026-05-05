import hashlib
import sqlite3
import tkinter as tk
from tkinter import ttk, messagebox, filedialog
from datetime import datetime
import csv

# ================ CONFIGURACIÓN BD ================
conexion = sqlite3.connect("inventario.db")
cursor = conexion.cursor()

def cerrar_conexion():
    """Cierra la conexión a la BD y la ventana"""
    conexion.close()
    root.destroy()

# Crear tablas
cursor.execute('''
CREATE TABLE IF NOT EXISTS usuarios (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    nombre TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS productos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    nombre TEXT NOT NULL UNIQUE,
    unidad TEXT NOT NULL,
    categoria TEXT DEFAULT 'General',
    fecha_creacion TEXT
)
''')

cursor.execute('''
CREATE TABLE IF NOT EXISTS movimientos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    producto_id INTEGER,
    tipo TEXT,
    cantidad REAL,
    fecha TEXT,
    nota TEXT,
    FOREIGN KEY(producto_id) REFERENCES productos(id)
)
''')

conexion.commit()

# ================ FUNCIONES AUXILIARES ================

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def crear_usuario_default():
    cursor.execute("SELECT id FROM usuarios WHERE username='admin'")
    if not cursor.fetchone():
        cursor.execute(
            "INSERT INTO usuarios (username, password, nombre) VALUES (?, ?, ?)",
            ("admin", hash_password("admin"), "Administrador")
        )
        conexion.commit()

crear_usuario_default()


def validar_login():
    usuario = entry_user.get_clean()
    password = entry_password.get()

    if not usuario or not password:
        label_login_message.config(text="Usuario y contraseña son obligatorios", fg="#ff6666")
        return

    cursor.execute(
        "SELECT nombre FROM usuarios WHERE username=? AND password=?",
        (usuario, hash_password(password))
    )
    resultado = cursor.fetchone()
    if not resultado:
        label_login_message.config(text="Usuario o contraseña incorrectos", fg="#ff6666")
        return

    nombre_usuario = resultado[0] or usuario
    mostrar_app(nombre_usuario)


def mostrar_app(nombre_usuario):
    login_frame.pack_forget()
    app_frame.pack(fill="both", expand=True)
    label_welcome.config(text=f"Bienvenido, {nombre_usuario}")
    actualizar_lista_productos()
    cargar_tabla_productos()
    actualizar_estadisticas()
    cargar_reporte()


def cerrar_sesion():
    app_frame.pack_forget()
    login_frame.pack(fill="both", expand=True)
    entry_user.delete(0, tk.END)
    entry_user._mostrar_placeholder()
    entry_password.delete(0, tk.END)
    label_login_message.config(text="Ingrese usuario y contraseña", fg="#cbd5e1")

class PlaceholderEntry(tk.Entry):
    """Entry con placeholder que desaparece al escribir"""
    def __init__(self, parent, placeholder, **kwargs):
        super().__init__(parent, **kwargs)
        self.placeholder = placeholder
        self.placeholder_color = "#999"
        self.default_color = self.cget("fg")
        
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        
        self._mostrar_placeholder()
    
    def _mostrar_placeholder(self):
        if self.get() == "":
            self.insert(0, self.placeholder)
            self.config(fg=self.placeholder_color)
    
    def _on_focus_in(self, event):
        if self.get() == self.placeholder:
            self.delete(0, tk.END)
            self.config(fg=self.default_color)
    
    def _on_focus_out(self, event):
        if self.get() == "":
            self._mostrar_placeholder()
    
    def get_clean(self):
        """Obtiene el valor sin placeholder"""
        valor = self.get()
        return "" if valor == self.placeholder else valor

def obtener_stock(pid):
    """Calcula el stock actual de un producto"""
    cursor.execute("SELECT SUM(cantidad) FROM movimientos WHERE producto_id=? AND tipo='entrada'", (pid,))
    entradas = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT SUM(cantidad) FROM movimientos WHERE producto_id=? AND tipo='salida'", (pid,))
    salidas = cursor.fetchone()[0] or 0
    
    return entradas - salidas

def limpiar_campos_producto():
    """Limpia los campos de producto"""
    entry_nombre.delete(0, tk.END)
    entry_nombre._mostrar_placeholder()
    unidad_var.set("unidad")
    entry_categoria.delete(0, tk.END)
    entry_categoria._mostrar_placeholder()

def limpiar_campos_movimiento():
    """Limpia los campos de movimiento"""
    combo_producto_mov.set("")
    entry_cantidad_mov.delete(0, tk.END)
    entry_cantidad_mov._mostrar_placeholder()
    entry_fecha_mov.delete(0, tk.END)
    entry_fecha_mov.insert(0, datetime.now().strftime("%Y-%m-%d"))
    entry_nota_mov.delete(0, tk.END)
    entry_nota_mov._mostrar_placeholder()

# ================ FUNCIONES PRODUCTOS ================

def agregar_producto():
    """Agrega un nuevo producto"""
    nombre = entry_nombre.get_clean()
    unidad = unidad_var.get().strip() or "unidad"
    categoria = entry_categoria.get_clean() or "General"
    
    if not nombre or not unidad:
        messagebox.showerror("Error", "Completa nombre y unidad")
        return
    
    try:
        cursor.execute(
            "INSERT INTO productos (nombre, unidad, categoria, fecha_creacion) VALUES (?, ?, ?, ?)",
            (nombre, unidad, categoria, datetime.now().strftime("%Y-%m-%d %H:%M"))
        )
        conexion.commit()
        messagebox.showinfo("✓ Éxito", f"Producto '{nombre}' agregado")
        limpiar_campos_producto()
        cargar_tabla_productos()
        actualizar_estadisticas()
    except sqlite3.IntegrityError:
        messagebox.showerror("Error", "El producto ya existe")

def editar_producto():
    """Edita el producto seleccionado"""
    seleccion = tabla_productos.selection()
    if not seleccion:
        messagebox.showwarning("Aviso", "Selecciona un producto")
        return
    
    item = tabla_productos.item(seleccion)
    pid = item["values"][0]
    
    ventana_editar = tk.Toplevel(root)
    ventana_editar.title("Editar Producto")
    ventana_editar.geometry("400x200")
    ventana_editar.configure(bg="#0f172a")
    
    cursor.execute("SELECT nombre, unidad, categoria FROM productos WHERE id=?", (pid,))
    nombre_actual, unidad_actual, categoria_actual = cursor.fetchone()
    
    tk.Label(ventana_editar, text="Nombre:", bg="#0f172a", fg="white").grid(row=0, column=0, padx=10, pady=5, sticky="w")
    entry_nombre_edit = tk.Entry(ventana_editar, width=30)
    entry_nombre_edit.insert(0, nombre_actual)
    entry_nombre_edit.grid(row=0, column=1, padx=10, pady=5)
    
    tk.Label(ventana_editar, text="Unidad:", bg="#0f172a", fg="white").grid(row=1, column=0, padx=10, pady=5, sticky="w")
    entry_unidad_edit = ttk.Combobox(
        ventana_editar,
        values=["unidad", "cantidad", "kg", "L", "pieza", "paquete"],
        width=28,
        state="readonly",
        style="Custom.TCombobox"
    )
    entry_unidad_edit.set(unidad_actual)
    entry_unidad_edit.grid(row=1, column=1, padx=10, pady=5)
    
    tk.Label(ventana_editar, text="Categoría:", bg="#0f172a", fg="white").grid(row=2, column=0, padx=10, pady=5, sticky="w")
    entry_categoria_edit = tk.Entry(ventana_editar, width=30)
    entry_categoria_edit.insert(0, categoria_actual)
    entry_categoria_edit.grid(row=2, column=1, padx=10, pady=5)
    
    def guardar_cambios():
        nuevo_nombre = entry_nombre_edit.get().strip()
        nueva_unidad = entry_unidad_edit.get().strip()
        nueva_categoria = entry_categoria_edit.get().strip() or "General"
        
        if not nuevo_nombre or not nueva_unidad:
            messagebox.showerror("Error", "Completa todos los campos")
            return
        
        try:
            cursor.execute(
                "UPDATE productos SET nombre=?, unidad=?, categoria=? WHERE id=?",
                (nuevo_nombre, nueva_unidad, nueva_categoria, pid)
            )
            conexion.commit()
            messagebox.showinfo("✓ Éxito", "Producto actualizado")
            ventana_editar.destroy()
            cargar_tabla_productos()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "El nombre ya existe")
    
    tk.Button(ventana_editar, text="Guardar", command=guardar_cambios, bg="#2b313d", fg="#e2e8f0").grid(row=3, column=0, columnspan=2, pady=20)

def eliminar_producto():
    """Elimina el producto seleccionado"""
    seleccion = tabla_productos.selection()
    if not seleccion:
        messagebox.showwarning("Aviso", "Selecciona un producto")
        return
    
    item = tabla_productos.item(seleccion)
    pid = item["values"][0]
    nombre = item["values"][1]
    
    if messagebox.askyesno("Confirmar", f"¿Eliminar '{nombre}' y todo su historial?"):
        cursor.execute("DELETE FROM movimientos WHERE producto_id=?", (pid,))
        cursor.execute("DELETE FROM productos WHERE id=?", (pid,))
        conexion.commit()
        messagebox.showinfo("✓ Éxito", "Producto eliminado")
        cargar_tabla_productos()
        actualizar_estadisticas()

# ================ FUNCIONES MOVIMIENTOS ================

def registrar_entrada():
    """Registra una entrada de producto"""
    registrar_movimiento("entrada")

def registrar_salida():
    """Registra una salida de producto"""
    registrar_movimiento("salida")

def registrar_movimiento(tipo):
    """Registra un movimiento (entrada/salida)"""
    try:
        pid = obtener_id_producto_seleccionado()
        cant = float(entry_cantidad_mov.get_clean())
        nota = entry_nota_mov.get_clean()
        fecha_recibida = entry_fecha_mov.get_clean() or datetime.now().strftime("%Y-%m-%d")
        fecha = datetime.strptime(fecha_recibida, "%Y-%m-%d").strftime("%Y-%m-%d %H:%M:%S")
    except ValueError:
        messagebox.showerror("Error", "Revisa la fecha y la cantidad. El formato de fecha debe ser AAAA-MM-DD")
        return
    
    if pid is None:
        messagebox.showerror("Error", "Selecciona un producto válido")
        return
    
    if cant <= 0:
        messagebox.showerror("Error", "La cantidad debe ser mayor a 0")
        return
    
    # Verificar que el producto existe
    cursor.execute("SELECT nombre FROM productos WHERE id=?", (pid,))
    resultado = cursor.fetchone()
    if not resultado:
        messagebox.showerror("Error", "Producto no existe")
        return
    
    nombre_producto = resultado[0]
    stock = obtener_stock(pid)
    
    if tipo == "salida" and cant > stock:
        messagebox.showerror("Error", f"Stock insuficiente.\nStock actual: {stock:.2f}")
        return
    
    cursor.execute(
        "INSERT INTO movimientos (producto_id, tipo, cantidad, fecha, nota) VALUES (?, ?, ?, ?, ?)",
        (pid, tipo, cant, fecha, nota)
    )
    conexion.commit()
    
    icono = "+" if tipo == "entrada" else "-"
    messagebox.showinfo("✓ Éxito", f"{icono} {tipo.capitalize()} registrada para '{nombre_producto}'")
    limpiar_campos_movimiento()
    cargar_tabla_productos()
    cargar_historial(pid)
    actualizar_estadisticas()

# ================ FUNCIONES TABLA PRODUCTOS ================

def cargar_tabla_productos(filtro=""):
    """Carga la tabla de productos con filtro opcional"""
    for fila in tabla_productos.get_children():
        tabla_productos.delete(fila)
    
    cursor.execute("SELECT * FROM productos")
    
    row_colors = ["row1", "row2", "row3", "row4"]
    for index, p in enumerate(cursor.fetchall()):
        # Aplicar filtro
        if filtro and filtro.lower() not in p[1].lower():
            continue
        
        stock = obtener_stock(p[0])
        color = "green" if stock > 0 else "red"
        row_tag = row_colors[index % len(row_colors)]
        
        items = (p[0], p[1], p[2], p[3], f"{stock:.2f}")
        tabla_productos.insert("", "end", values=items, tags=(color, row_tag))
    
    tabla_productos.tag_configure("green", foreground="green")
    tabla_productos.tag_configure("red", foreground="red")
    tabla_productos.tag_configure("row1", background="#111827")
    tabla_productos.tag_configure("row2", background="#131c2f")
    tabla_productos.tag_configure("row3", background="#152239")
    tabla_productos.tag_configure("row4", background="#182b3d")
    actualizar_lista_productos()

def actualizar_lista_productos():
    """Actualiza la lista de productos disponibles en el combo de movimientos"""
    cursor.execute("SELECT id, nombre FROM productos ORDER BY nombre")
    opciones = [f"{pid} - {nombre}" for pid, nombre in cursor.fetchall()]
    combo_producto_mov['values'] = opciones


def obtener_id_producto_seleccionado():
    """Devuelve el producto seleccionado del combo o None"""
    valor = combo_producto_mov.get().strip()
    if not valor:
        return None
    try:
        return int(valor.split(" - ")[0])
    except (ValueError, IndexError):
        return None


def llenar_movimiento(pid):
    """Automatiza el llenado del formulario de movimiento desde la selección de producto"""
    cursor.execute("SELECT nombre, unidad, categoria FROM productos WHERE id=?", (pid,))
    producto = cursor.fetchone()
    if not producto:
        return
    nombre, unidad, categoria = producto
    combo_producto_mov.set(f"{pid} - {nombre}")
    stock = obtener_stock(pid)
    label_detalle_producto.config(text=f"Producto: {nombre} | Unidad: {unidad} | Categoría: {categoria} | Stock: {stock:.2f}")
    notebook.select(frame_movimientos)


def buscar_producto(*args):
    """Busca producto en tiempo real"""
    filtro = busqueda_var.get()
    cargar_tabla_productos(filtro)

def producto_seleccionado(event=None):
    """Muestra historial del producto seleccionado"""
    seleccion = tabla_productos.selection()
    if seleccion:
        item = tabla_productos.item(seleccion)
        pid = item["values"][0]
        cargar_historial(pid)
        llenar_movimiento(pid)

# ================ FUNCIONES HISTORIAL ================

def cargar_historial(pid=None):
    """Carga el historial de movimientos de un producto"""
    for fila in tabla_historial.get_children():
        tabla_historial.delete(fila)
    
    if not pid:
        return
    
    cursor.execute(
        "SELECT m.id, p.nombre, m.tipo, m.cantidad, m.fecha, m.nota FROM movimientos m "
        "JOIN productos p ON m.producto_id = p.id WHERE m.producto_id=? ORDER BY m.fecha DESC",
        (pid,)
    )
    
    row_colors = ["hist1", "hist2", "hist3", "hist4"]
    for index, mov in enumerate(cursor.fetchall()):
        color = "blue" if mov[2] == "entrada" else "orange"
        row_tag = row_colors[index % len(row_colors)]
        tabla_historial.insert("", "end", values=mov, tags=(color, row_tag))
    
    tabla_historial.tag_configure("blue", foreground="blue")
    tabla_historial.tag_configure("orange", foreground="orange")
    tabla_historial.tag_configure("hist1", background="#111827")
    tabla_historial.tag_configure("hist2", background="#131c2f")
    tabla_historial.tag_configure("hist3", background="#152239")
    tabla_historial.tag_configure("hist4", background="#182b3d")

# ================ FUNCIONES ESTADÍSTICAS ================

def actualizar_estadisticas():
    """Actualiza las estadísticas generales"""
    cursor.execute("SELECT COUNT(*) FROM productos")
    total_productos = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(cantidad) FROM movimientos WHERE tipo='entrada'")
    total_entradas = cursor.fetchone()[0] or 0
    
    cursor.execute("SELECT SUM(cantidad) FROM movimientos WHERE tipo='salida'")
    total_salidas = cursor.fetchone()[0] or 0
    
    stock_total = total_entradas - total_salidas
    
    label_stats.config(text=f"{total_productos}")
    label_entradas.config(text=f"{total_entradas:.2f}")
    label_salidas.config(text=f"{total_salidas:.2f}")


def cargar_reporte():
    """Genera los datos del reporte gráfico y la tabla resumen"""
    cursor.execute(
        "SELECT p.nombre, p.unidad, p.categoria, "
        "SUM(CASE WHEN m.tipo='entrada' THEN m.cantidad ELSE 0 END) AS entradas, "
        "SUM(CASE WHEN m.tipo='salida' THEN m.cantidad ELSE 0 END) AS salidas "
        "FROM productos p "
        "LEFT JOIN movimientos m ON p.id = m.producto_id "
        "GROUP BY p.id "
        "ORDER BY entradas - salidas DESC"
    )
    filas = cursor.fetchall()

    total_productos = len(filas)
    total_entradas = sum(f[3] or 0 for f in filas)
    total_salidas = sum(f[4] or 0 for f in filas)

    label_report_prod.config(text=f"{total_productos}")
    label_report_entr.config(text=f"{total_entradas:.2f}")
    label_report_sal.config(text=f"{total_salidas:.2f}")

    # Dibujar gráfico de barras de los productos con mayor stock
    stocks = [(f[0], (f[3] or 0) - (f[4] or 0)) for f in filas]
    max_stock = max((s for _, s in stocks), default=1)
    canvas_reporte.delete("all")
    canvas_reporte.create_text(20, 18, anchor="w", text="Productos con mayor stock", fill="#e2e8f0", font=("Segoe UI", 10, "bold"))

    bar_top = 50
    bar_height = 26
    gap = 16
    x_offset = 180
    chart_width = 560

    color_palette = ["#3b82f6", "#10b981", "#f59e0b", "#ec4899", "#8b5cf6"]
    for index, (nombre, stock) in enumerate(stocks[:5]):
        y = bar_top + index * (bar_height + gap)
        bar_length = int((abs(stock) / max_stock) * chart_width) if max_stock else 0
        bar_color = color_palette[index % len(color_palette)]
        canvas_reporte.create_rectangle(x_offset, y, x_offset + bar_length, y + bar_height, fill=bar_color, outline="")
        canvas_reporte.create_text(16, y + bar_height / 2, anchor="w", text=nombre, fill="#e2e8f0", font=("Segoe UI", 9))
        canvas_reporte.create_text(x_offset + bar_length + 8, y + bar_height / 2, anchor="w", text=f"{stock:.2f}", fill="#e2e8f0", font=("Segoe UI", 9, "bold"))

    # Tabla resumen
    row_colors = ["rep1", "rep2", "rep3", "rep4"]
    for fila in tabla_reporte.get_children():
        tabla_reporte.delete(fila)
    for index, (nombre, unidad, categoria, entradas, salidas) in enumerate(filas):
        stock = (entradas or 0) - (salidas or 0)
        row_tag = row_colors[index % len(row_colors)]
        tabla_reporte.insert("", "end", values=(nombre, unidad, categoria, f"{entradas or 0:.2f}", f"{salidas or 0:.2f}", f"{stock:.2f}"), tags=(row_tag,))
    tabla_reporte.tag_configure("rep1", background="#08574B")
    tabla_reporte.tag_configure("rep2", background="#08574B")
    tabla_reporte.tag_configure("rep3", background="#08574B")
    tabla_reporte.tag_configure("rep4", background="#08574B")


# ================ EXPORTAR DATOS ================

def exportar_csv():
    """Exporta los datos a un archivo CSV"""
    archivo = filedialog.asksaveasfilename(
        defaultextension=".csv",
        filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
        initialfile=f"inventario_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    )
    
    if not archivo:
        return
    
    try:
        with open(archivo, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)
            writer.writerow(["ID", "Producto", "Unidad", "Categoría", "Stock Actual"])
            
            cursor.execute("SELECT * FROM productos")
            for p in cursor.fetchall():
                stock = obtener_stock(p[0])
                writer.writerow([p[0], p[1], p[2], p[3], stock])
        
        messagebox.showinfo("✓ Éxito", f"Datos exportados a:\n{archivo}")
    except Exception as e:
        messagebox.showerror("Error", f"No se pudo exportar: {str(e)}")

# ================ INTERFAZ GRÁFICA ================

root = tk.Tk()
root.title("Tamales de Chincha y Otros SAC - Sistema de Inventario")
root.geometry("1320x780")
root.configure(bg="#111827")

style = ttk.Style()
style.theme_use("clam")
style.configure("Treeview.Heading", background="#161f2d", foreground="#d1d5db", font=("Segoe UI", 10, "bold"), relief="flat")
style.configure("Treeview", background="#0d111a", fieldbackground="#0d111a", foreground="#e2e8f0", rowheight=28)
style.map("Treeview", background=[('selected', '#1f2937')], foreground=[('selected', 'white')])
style.configure("TNotebook", background="#0d111a", borderwidth=0)
style.configure("TNotebook.Tab", background="#161f2d", foreground="#cbd5e1", padding=[14, 8], font=("Segoe UI", 10, "bold"))
style.map("TNotebook.Tab", background=[('selected', '#1f2937')], foreground=[('selected', '#e2e8f0')])
style.configure("TButton", font=("Segoe UI", 9, "bold"), padding=6, background="#2b313d", foreground="#e2e8f0")
style.configure("Accent.TButton", background="#2b313d", foreground="#e2e8f0")
style.map("Accent.TButton", background=[('active', '#343d4a')])
style.configure("Success.TButton", background="#2b313d", foreground="#e2e8f0")
style.map("Success.TButton", background=[('active', '#343d4a')])
style.configure("Danger.TButton", background="#2b313d", foreground="#e2e8f0")
style.map("Danger.TButton", background=[('active', '#343d4a')])
style.configure("TEntry", fieldbackground="#0d111a", foreground="black", background="#0d111a")
style.configure("Custom.TCombobox", fieldbackground="white", foreground="black", background="white", bordercolor="#334155", lightcolor="#334155", darkcolor="#334155", borderwidth=1, relief="solid")
style.map("Custom.TCombobox",
    fieldbackground=[('readonly', 'white'), ('!disabled', 'white')],
    background=[('readonly', 'white'), ('!disabled', 'white')],
    foreground=[('readonly', 'black'), ('!disabled', 'black')]
)
style.configure("Header.TLabel", background="#111827", foreground="#e2e8f0", font=("Segoe UI", 12, "bold"))
style.configure("SubHeader.TLabel", background="#111827", foreground="#94a3b8", font=("Segoe UI", 9))
style.configure("Card.TFrame", background="#111827")
style.configure("Content.TFrame", background="#0f172a")
style.configure("Form.TFrame", background="#111827")
style.configure("FormLabel.TLabel", background="#111827", foreground="#94a3b8", font=("Segoe UI", 9))
style.configure("Action.TButton", background="#2b313d", foreground="#e2e8f0")

# ========== LOGIN ==========
login_frame = tk.Frame(root, bg="#080e1d")
login_frame.pack(fill="both", expand=True)

card_login = tk.Frame(login_frame, bg="#111827", bd=0, relief="ridge")
card_login.place(relx=0.5, rely=0.5, anchor="center", width=520, height=390)
card_login.config(padx=24, pady=20)

accent_line = tk.Frame(card_login, bg="#1f2937", height=4)
accent_line.pack(fill="x", side="top")

tk.Label(card_login, text="Tamales de Chincha y Otros SAC", fg="#e2e8f0", bg="#111827", font=("Segoe UI", 20, "bold")).pack(pady=(20, 6))

tk.Label(card_login, text="Sistema de inventario clásico para tamales y variedad de productos", fg="#cbd5e1", bg="#111827", font=("Segoe UI", 9)).pack(pady=(0, 20))

entry_user = PlaceholderEntry(card_login, "Usuario", fg="#000000", width=34)
entry_user.pack(pady=8)
entry_user.bind("<Return>", lambda event: validar_login())

entry_password = tk.Entry(card_login, width=34, show="*", fg="black", bg="#e7ebf5", insertbackground="black", relief="flat", highlightthickness=1, highlightbackground="#334155", highlightcolor="#334155")
entry_password.pack(pady=8)
entry_password.bind("<Return>", lambda event: validar_login())

button_login = tk.Button(card_login, text="Entrar", bg="#334155", fg="#e2e8f0", width=26, command=lambda: validar_login())
button_login.pack(pady=14)

label_login_message = tk.Label(card_login, text="Usuario por defecto: admin / admin", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9))
label_login_message.pack(pady=(6, 0))

# ========== APLICACIÓN PRINCIPAL ==========
app_frame = tk.Frame(root, bg="#0f172a")

menu = tk.Frame(app_frame, bg="#111827", width=280)
menu.pack(side="left", fill="y", padx=0)
menu.pack_propagate(False)

tk.Label(menu, text="Tamales de Chincha y Otros SAC", fg="#cbd5e1", bg="#111827",
         font=("Segoe UI", 16, "bold"), pady=14, padx=16).pack(pady=(20, 10), anchor="w")

tk.Label(menu, text="Panel de control", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=16)
label_welcome = tk.Label(menu, text="Bienvenido", fg="#e2e8f0", bg="#111827", font=("Segoe UI", 11), wraplength=200)
label_welcome.pack(pady=8, anchor="w", padx=16)

tk.Button(menu, text="Cerrar sesión", command=lambda: cerrar_sesion(), bg="#2b313d", fg="#e2e8f0", padx=12).pack(pady=10, anchor="w", padx=16)

panel_info = tk.Frame(menu, bg="#111827", bd=0, relief="flat")
panel_info.pack(fill="x", padx=16, pady=(10, 0))

tk.Label(panel_info, text="Estado del sistema", fg="#cbd5e1", bg="#111827", font=("Segoe UI", 9, "bold")).pack(anchor="w", pady=(12, 8), padx=12)

tk.Label(panel_info, text="Activo y sincronizado", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12)
tk.Label(panel_info, text=f"Fecha: {datetime.now().strftime('%d/%m/%Y')}", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(4, 0))

tk.Label(panel_info, text="Versión 1.0", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(4, 14))

contenido = tk.Frame(app_frame, bg="#0f172a")
contenido.pack(side="right", expand=True, fill="both", padx=14, pady=14)

# Estadísticas
stats_frame = tk.Frame(contenido, bg="#080e1d")
stats_frame.pack(fill="x", padx=10, pady=(0, 10))

card_1 = tk.Frame(stats_frame, bg="#111827", bd=0, relief="flat")
card_1.pack(side="left", expand=True, fill="x", padx=5)
card_2 = tk.Frame(stats_frame, bg="#111827", bd=0, relief="flat")
card_2.pack(side="left", expand=True, fill="x", padx=5)
card_3 = tk.Frame(stats_frame, bg="#111827", bd=0, relief="flat")
card_3.pack(side="left", expand=True, fill="x", padx=5)

tk.Label(card_1, text="Productos registrados", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(12, 0))
label_stats = tk.Label(card_1, text="0", fg="#e2e8f0", bg="#111827", font=("Segoe UI", 18, "bold"))
label_stats.pack(anchor="w", padx=12, pady=(4, 14))

tk.Label(card_2, text="Entradas totales", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(12, 0))
label_entradas = tk.Label(card_2, text="0", fg="#e2e8f0", bg="#111827", font=("Segoe UI", 18, "bold"))
label_entradas.pack(anchor="w", padx=12, pady=(4, 14))

tk.Label(card_3, text="Salidas totales", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(12, 0))
label_salidas = tk.Label(card_3, text="0", fg="#e2e8f0", bg="#111827", font=("Segoe UI", 18, "bold"))
label_salidas.pack(anchor="w", padx=12, pady=(4, 14))

main_header = tk.Frame(contenido, bg="#080e1d")
main_header.pack(fill="x", padx=10, pady=(0, 10))

tk.Label(main_header, text="Panel de Inventario", fg="#e2e8f0", bg="#080e1d", font=("Segoe UI", 16, "bold")).pack(side="left")
export_button = tk.Button(main_header, text="Exportar CSV", bg="#2b313d", fg="#e2e8f0", padx=18, pady=6, command=exportar_csv)
export_button.pack(side="right")

separator_main = ttk.Separator(contenido, orient="horizontal")
separator_main.pack(fill="x", padx=10, pady=(0, 10))

# Crear Notebook (pestañas)
notebook = ttk.Notebook(contenido)
notebook.pack(fill="both", expand=True)

# ========== PESTAÑA 1: PRODUCTOS ==========
frame_productos = tk.Frame(notebook, bg="#0f172a")
notebook.add(frame_productos, text="Productos")

# Búsqueda
frame_busqueda = tk.Frame(frame_productos, bg="#0f172a")
frame_busqueda.pack(pady=10, fill="x", padx=10)

tk.Label(frame_busqueda, text="Buscar:", fg="#e2e8f0", bg="#0f172a").pack(side="left", padx=5)
busqueda_var = tk.StringVar()
busqueda_var.trace("w", buscar_producto)
entry_busqueda = tk.Entry(frame_busqueda, textvariable=busqueda_var, width=40)
entry_busqueda.pack(side="left", padx=5)

# Formulario agregar producto
frame_form_prod = tk.Frame(frame_productos, bg="#0b1120")
frame_form_prod.pack(pady=10, fill="both", expand=True, padx=10)

product_left = tk.Frame(frame_form_prod, bg="#111827", bd=1, relief="solid")
product_left.pack(side="left", fill="y", padx=(0, 12), pady=0)
product_left.configure(width=460)
product_left.pack_propagate(False)

tk.Label(product_left, text="Nuevo Producto", fg="#e2e8f0", bg="#111827", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=16, pady=(16, 8))

form_grid = tk.Frame(product_left, bg="#111827")
form_grid.pack(fill="x", padx=16, pady=5)

tk.Label(form_grid, text="Nombre", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).grid(row=0, column=0, padx=5, pady=10, sticky="w")
entry_nombre = PlaceholderEntry(form_grid, "Nombre del producto", fg="#e2e8f0", width=34)
entry_nombre.grid(row=0, column=1, padx=5, pady=10, sticky="w")

unidad_var = tk.StringVar(value="unidad")

tk.Label(form_grid, text="Unidad", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).grid(row=1, column=0, padx=5, pady=10, sticky="w")
entry_unidad = ttk.Combobox(
    form_grid,
    textvariable=unidad_var,
    values=["unidad", "cantidad", "kg", "L", "pieza", "paquete"],
    width=32,
    state="readonly",
    style="Custom.TCombobox"
)
entry_unidad.grid(row=1, column=1, padx=5, pady=10, sticky="w")
entry_unidad.set("unidad")

tk.Label(form_grid, text="Categoría", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).grid(row=2, column=0, padx=5, pady=10, sticky="w")
entry_categoria = PlaceholderEntry(form_grid, "Categoría", fg="#e2e8f0", width=34)
entry_categoria.grid(row=2, column=1, padx=5, pady=10, sticky="w")

botones_frame = tk.Frame(product_left, bg="#111827")
botones_frame.pack(fill="x", padx=16, pady=(8, 16))

tk.Button(botones_frame, text="Agregar", bg="#2b313d", fg="#e2e8f0", width=12,
          command=agregar_producto).pack(side="left", padx=4, pady=4)

tk.Button(botones_frame, text="Editar", bg="#2b313d", fg="#e2e8f0", width=12,
          command=editar_producto).pack(side="left", padx=4, pady=4)

tk.Button(botones_frame, text="Eliminar", bg="#2b313d", fg="#e2e8f0", width=12,
          command=eliminar_producto).pack(side="left", padx=4, pady=4)

label_detalle_producto = tk.Label(product_left, text="Selecciona un producto para ver detalles", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9))
label_detalle_producto.pack(anchor="w", padx=16, pady=(0, 16))

# Tabla productos
frame_tabla_prod = tk.Frame(frame_form_prod, bg="#0b1120")
frame_tabla_prod.pack(side="left", fill="both", expand=True, pady=0)

tabla_productos = ttk.Treeview(frame_tabla_prod, columns=("ID", "Nombre", "Unidad", "Categoría", "Stock"), show="headings", height=15)
tabla_productos.heading("ID", text="ID")
tabla_productos.heading("Nombre", text="Producto")
tabla_productos.heading("Unidad", text="Unidad")
tabla_productos.heading("Categoría", text="Categoría")
tabla_productos.heading("Stock", text="Stock")

tabla_productos.column("ID", width=50)
tabla_productos.column("Nombre", width=250)
tabla_productos.column("Unidad", width=100)
tabla_productos.column("Categoría", width=150)
tabla_productos.column("Stock", width=100)

tabla_productos.pack(fill="both", expand=True)
tabla_productos.bind("<<TreeviewSelect>>", producto_seleccionado)

# ========== PESTAÑA 2: MOVIMIENTOS ==========
frame_movimientos = tk.Frame(notebook, bg="#0f172a")
notebook.add(frame_movimientos, text="Movimientos")

# Formulario movimientos
frame_form_mov = tk.Frame(frame_movimientos, bg="#0b1120")
frame_form_mov.pack(fill="both", expand=True, padx=10, pady=10)

mov_left = tk.Frame(frame_form_mov, bg="#111827", bd=1, relief="solid")
mov_left.pack(side="left", fill="y", padx=(0, 12), pady=0)
mov_left.configure(width=460)
mov_left.pack_propagate(False)

tk.Label(mov_left, text="Registrar Movimiento", fg="#e2e8f0", bg="#111827", font=("Segoe UI", 11, "bold")).pack(anchor="w", padx=16, pady=(16, 10))

tk.Label(mov_left, text="Producto", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(0, 6))
combo_producto_mov = ttk.Combobox(mov_left, width=34, state="readonly", style="Custom.TCombobox")
combo_producto_mov.set("Selecciona ID - producto")
combo_producto_mov.pack(padx=16, pady=(0, 10))

tk.Label(mov_left, text="Cantidad", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(0, 6))
entry_cantidad_mov = PlaceholderEntry(mov_left, "Cantidad", fg="#e2e8f0", width=36)
entry_cantidad_mov.pack(padx=16, pady=(0, 10))

tk.Label(mov_left, text="Fecha recibida", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(0, 6))
entry_fecha_mov = PlaceholderEntry(
    mov_left,
    "AAAA-MM-DD",
    fg="#e2e8f0",
    bg="#0f172a",
    relief="flat",
    width=36,
    insertbackground="#e2e8f0",
    highlightthickness=1,
    highlightbackground="#334155",
    highlightcolor="#334155"
)
entry_fecha_mov.pack(padx=16, pady=(0, 10))
entry_fecha_mov.delete(0, tk.END)
entry_fecha_mov.insert(0, datetime.now().strftime("%Y-%m-%d"))
entry_fecha_mov.config(fg="#e2e8f0", bg="#0f172a", insertbackground="#e2e8f0")

tk.Label(mov_left, text="Observación", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=16, pady=(0, 6))
entry_nota_mov = PlaceholderEntry(mov_left, "Observación (opcional)", fg="#e2e8f0", width=36)
entry_nota_mov.pack(padx=16, pady=(0, 14))

action_buttons = tk.Frame(mov_left, bg="#111827")
action_buttons.pack(fill="x", padx=16, pady=(0, 16))

tk.Button(action_buttons, text="Entrada", bg="#2b313d", fg="#e2e8f0", width=14,
          command=registrar_entrada).pack(side="left", padx=4, pady=4)

tk.Button(action_buttons, text="Salida", bg="#2b313d", fg="#e2e8f0", width=14,
          command=registrar_salida).pack(side="left", padx=4, pady=4)

# Tabla historial
frame_tabla_hist = tk.Frame(frame_form_mov, bg="#0b1120")
frame_tabla_hist.pack(side="left", fill="both", expand=True, pady=0)

tk.Label(frame_tabla_hist, text="Historial de movimientos:", fg="#e2e8f0", bg="#0f172a", font=("Arial", 10, "bold")).pack()

tabla_historial = ttk.Treeview(frame_tabla_hist, columns=("ID", "Producto", "Tipo", "Cantidad", "Fecha", "Nota"), show="headings")
tabla_historial.heading("ID", text="ID")
tabla_historial.heading("Producto", text="Producto")
tabla_historial.heading("Tipo", text="Tipo")
tabla_historial.heading("Cantidad", text="Cantidad")
tabla_historial.heading("Fecha", text="Fecha")
tabla_historial.heading("Nota", text="Observación")

tabla_historial.column("ID", width=40)
tabla_historial.column("Producto", width=200)
tabla_historial.column("Tipo", width=80)
tabla_historial.column("Cantidad", width=100)
tabla_historial.column("Fecha", width=150)
tabla_historial.column("Nota", width=200)

tabla_historial.pack(fill="both", expand=True)

# ========== PESTAÑA 3: REPORTES ==========
frame_reportes = tk.Frame(notebook, bg="#0f172a")
notebook.add(frame_reportes, text="Reportes")

report_top = tk.Frame(frame_reportes, bg="#0f172a")
report_top.pack(fill="x", padx=16, pady=(16, 8))

card_r1 = tk.Frame(report_top, bg="#111827", bd=1, relief="solid")
card_r1.pack(side="left", expand=True, fill="x", padx=6)
card_r2 = tk.Frame(report_top, bg="#111827", bd=1, relief="solid")
card_r2.pack(side="left", expand=True, fill="x", padx=6)
card_r3 = tk.Frame(report_top, bg="#111827", bd=1, relief="solid")
card_r3.pack(side="left", expand=True, fill="x", padx=6)

tk.Label(card_r1, text="Productos totales", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(12, 0))
label_report_prod = tk.Label(card_r1, text="0", fg="#d1d5db", bg="#111827", font=("Segoe UI", 18, "bold"))
label_report_prod.pack(anchor="w", padx=12, pady=(4, 12))

tk.Label(card_r2, text="Entradas", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(12, 0))
label_report_entr = tk.Label(card_r2, text="0", fg="#d1d5db", bg="#111827", font=("Segoe UI", 18, "bold"))
label_report_entr.pack(anchor="w", padx=12, pady=(4, 12))

tk.Label(card_r3, text="Salidas", fg="#94a3b8", bg="#111827", font=("Segoe UI", 9)).pack(anchor="w", padx=12, pady=(12, 0))
label_report_sal = tk.Label(card_r3, text="0", fg="#d1d5db", bg="#111827", font=("Segoe UI", 18, "bold"))
label_report_sal.pack(anchor="w", padx=12, pady=(4, 12))

report_chart = tk.Frame(frame_reportes, bg="#0f172a")
report_chart.pack(fill="x", padx=16, pady=(0, 10))

canvas_reporte = tk.Canvas(report_chart, bg="#0f172a", height=240, highlightthickness=0)
canvas_reporte.pack(fill="x")

report_table_frame = tk.Frame(frame_reportes, bg="#0f172a")
report_table_frame.pack(fill="both", expand=True, padx=16, pady=(0, 10))

tk.Label(report_table_frame, text="Resumen de productos", fg="#e2e8f0", bg="#0f172a", font=("Segoe UI", 12, "bold")).pack(anchor="w", pady=(0, 10))

tabla_reporte = ttk.Treeview(report_table_frame, columns=("Producto", "Unidad", "Categoría", "Entradas", "Salidas", "Stock"), show="headings", height=10)
tabla_reporte.heading("Producto", text="Producto")
tabla_reporte.heading("Unidad", text="Unidad")
tabla_reporte.heading("Categoría", text="Categoría")
tabla_reporte.heading("Entradas", text="Entradas")
tabla_reporte.heading("Salidas", text="Salidas")
tabla_reporte.heading("Stock", text="Stock")
tabla_reporte.column("Producto", width=220)
tabla_reporte.column("Unidad", width=100)
tabla_reporte.column("Categoría", width=130)
tabla_reporte.column("Entradas", width=100)
tabla_reporte.column("Salidas", width=100)
tabla_reporte.column("Stock", width=100)
tabla_reporte.pack(fill="both", expand=True)

report_footer = tk.Frame(frame_reportes, bg="#0f172a")
report_footer.pack(fill="x", padx=16, pady=(0, 16))

tk.Button(report_footer, text="Exportar a CSV", bg="#2b313d", fg="#e2e8f0", padx=30, pady=10, font=("Segoe UI", 11),
          command=exportar_csv).pack(side="right")

# ========== BARRA INFERIOR ==========
frame_inferior = tk.Frame(app_frame, bg="#111827")
frame_inferior.pack(side="bottom", fill="x", padx=10, pady=10)

tk.Button(frame_inferior, text="Refrescar", command=lambda: [cargar_tabla_productos(), actualizar_estadisticas(), actualizar_lista_productos(), cargar_reporte()],
          bg="#2b313d", fg="#e2e8f0", padx=20).pack(side="left", padx=5)

tk.Button(frame_inferior, text="Salir", command=cerrar_conexion,
          bg="#2b313d", fg="#e2e8f0", padx=20).pack(side="right", padx=5)

root.protocol("WM_DELETE_WINDOW", cerrar_conexion)
root.mainloop()

