import os
import sqlite3
from datetime import datetime
from flask import Flask, render_template, request, redirect, flash

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "gestor-inventario-clave-segura")

def conectar_db():
    conexion = sqlite3.connect("inventario.db")
    conexion.row_factory = sqlite3.Row
    return conexion

def crear_tablas():
    conexion = conectar_db()
    cursor = conexion.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS productos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            categoria TEXT NOT NULL,
            precio REAL NOT NULL,
            stock INTEGER NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS movimientos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            producto_id INTEGER,
            tipo TEXT NOT NULL,
            cantidad INTEGER NOT NULL,
            fecha TEXT NOT NULL,
            FOREIGN KEY (producto_id) REFERENCES productos (id) ON DELETE SET NULL
        )
    """)

    conexion.commit()
    conexion.close()

crear_tablas()

@app.route("/")
def inicio():
    busqueda = request.args.get("busqueda", "").strip()
    categoria_filtro = request.args.get("categoria", "").strip()

    conexion = conectar_db()
    try:
        query = "SELECT * FROM productos WHERE 1=1"
        params = []

        if busqueda:
            query += " AND nombre LIKE ?"
            params.append(f"%{busqueda}%")

        if categoria_filtro:
            query += " AND categoria = ?"
            params.append(categoria_filtro)

        query += " ORDER BY id DESC"
        productos = conexion.execute(query, params).fetchall()

        categorias = conexion.execute(
            "SELECT DISTINCT categoria FROM productos ORDER BY categoria ASC"
        ).fetchall()

        total_productos = conexion.execute("SELECT COUNT(*) FROM productos").fetchone()[0]
        unidades_totales = conexion.execute("SELECT COALESCE(SUM(stock), 0) FROM productos").fetchone()[0]
        productos_bajo_stock = conexion.execute("SELECT COUNT(*) FROM productos WHERE stock <= 5").fetchone()[0]

    finally:
        conexion.close()

    return render_template(
        "index.html",
        productos=productos,
        categorias=categorias,
        total_productos=total_productos,
        unidades_totales=unidades_totales,
        productos_bajo_stock=productos_bajo_stock,
        busqueda=busqueda,
        categoria_filtro=categoria_filtro
    )

@app.route("/agregar", methods=["POST"])
def agregar():
    nombre = request.form["nombre"].strip()
    categoria = request.form["categoria"].strip()
    precio = request.form["precio"].strip()
    stock = request.form["stock"].strip()

    if not nombre or not categoria or not precio or not stock:
        flash("Todos los campos son obligatorios.", "error")
        return redirect("/")

    conexion = conectar_db()
    try:
        cursor = conexion.cursor()
        cursor.execute(
            "INSERT INTO productos (nombre, categoria, precio, stock) VALUES (?, ?, ?, ?)",
            (nombre, categoria, float(precio), int(stock))
        )
        producto_id = cursor.lastrowid

        cursor.execute(
            "INSERT INTO movimientos (producto_id, tipo, cantidad, fecha) VALUES (?, ?, ?, ?)",
            (producto_id, "entrada", int(stock), datetime.now().strftime("%d/%m/%Y %H:%M"))
        )
        conexion.commit()
        flash(f'Producto "{nombre}" agregado con éxito.', "exito")
    except Exception as e:
        conexion.rollback()
        flash("Ocurrió un error al agregar el producto.", "error")
    finally:
        conexion.close()

    return redirect("/")

@app.route("/modificar_stock/<int:id>", methods=["POST"])
def modificar_stock(id):
    accion = request.form.get("accion")
    cantidad = int(request.form.get("cantidad", 0))

    if cantidad <= 0:
        flash("La cantidad debe ser mayor a 0.", "error")
        return redirect("/")

    conexion = conectar_db()
    try:
        producto = conexion.execute("SELECT * FROM productos WHERE id = ?", (id,)).fetchone()

        if not producto:
            flash("Producto no encontrado.", "error")
            return redirect("/")

        stock_actual = producto["stock"]

        if accion == "sumar":
            nuevo_stock = stock_actual + cantidad
            tipo_movimiento = "entrada"
        elif accion == "restar":
            if cantidad > stock_actual:
                flash("No hay suficiente stock disponible.", "error")
                return redirect("/")
            nuevo_stock = stock_actual - cantidad
            tipo_movimiento = "salida"
        else:
            flash("Acción no válida.", "error")
            return redirect("/")

        conexion.execute("UPDATE productos SET stock = ? WHERE id = ?", (nuevo_stock, id))
        conexion.execute(
            "INSERT INTO movimientos (producto_id, tipo, cantidad, fecha) VALUES (?, ?, ?, ?)",
            (id, tipo_movimiento, cantidad, datetime.now().strftime("%d/%m/%Y %H:%M"))
        )
        conexion.commit()
        flash(f'Stock de "{producto["nombre"]}" actualizado correctamente.', "exito")
    except Exception:
        conexion.rollback()
        flash("Ocurrió un error al modificar el stock.", "error")
    finally:
        conexion.close()

    return redirect("/")

@app.route("/editar/<int:id>", methods=["GET", "POST"])
def editar(id):
    conexion = conectar_db()
    try:
        if request.method == "POST":
            nombre = request.form["nombre"].strip()
            categoria = request.form["categoria"].strip()
            precio = float(request.form["precio"])
            nuevo_stock = int(request.form["stock"])

            prod_actual = conexion.execute("SELECT stock FROM productos WHERE id = ?", (id,)).fetchone()
            
            if prod_actual:
                stock_anterior = prod_actual["stock"]
                diferencia = nuevo_stock - stock_anterior

                conexion.execute(
                    "UPDATE productos SET nombre = ?, categoria = ?, precio = ?, stock = ? WHERE id = ?",
                    (nombre, categoria, precio, nuevo_stock, id)
                )

                if diferencia != 0:
                    tipo = "entrada" if diferencia > 0 else "salida"
                    conexion.execute(
                        "INSERT INTO movimientos (producto_id, tipo, cantidad, fecha) VALUES (?, ?, ?, ?)",
                        (id, tipo, abs(diferencia), datetime.now().strftime("%d/%m/%Y %H:%M"))
                    )

                conexion.commit()
                flash(f'Producto "{nombre}" actualizado correctamente.', "exito")

            return redirect("/")

        producto = conexion.execute("SELECT * FROM productos WHERE id = ?", (id,)).fetchone()
    finally:
        conexion.close()

    if producto is None:
        flash("El producto no existe.", "error")
        return redirect("/")

    return render_template("editar.html", producto=producto)

@app.route("/eliminar/<int:id>")
def eliminar(id):
    conexion = conectar_db()
    try:
        producto = conexion.execute("SELECT nombre FROM productos WHERE id = ?", (id,)).fetchone()
        if producto:
            conexion.execute("DELETE FROM productos WHERE id = ?", (id,))
            conexion.commit()
            flash(f'Producto "{producto["nombre"]}" eliminado.', "exito")
        else:
            flash("El producto no existe.", "error")
    finally:
        conexion.close()

    return redirect("/")

@app.route("/historial")
def historial():
    conexion = conectar_db()
    try:
        movimientos = conexion.execute("""
            SELECT 
                movimientos.id, 
                movimientos.tipo, 
                movimientos.cantidad, 
                movimientos.fecha,
                COALESCE(productos.nombre, 'Producto Eliminado') AS nombre
            FROM movimientos
            LEFT JOIN productos ON movimientos.producto_id = productos.id
            ORDER BY movimientos.id DESC
        """).fetchall()
    finally:
        conexion.close()

    return render_template("historial.html", movimientos=movimientos)

@app.errorhandler(404)
def no_encontrado(e):
    return render_template("404.html"), 404

if __name__ == "__main__":
    app.run(debug=True)