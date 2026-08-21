# 📦 Gestor de Inventario de Productos

Sistema de gestión de inventario y control de stock desarrollado en Python con Flask y SQLite, diseñado para administrar productos, categorías y registrar movimientos en tiempo real.

## 🚀 Características
- **Control de Stock y Productos:** Alta, baja y modificación de productos con validación de stock.
- **Historial de Movimientos:** Registro detallado de entradas y salidas de mercancía para auditoría.
- **Manejo de Errores Custom:** Página de error 404 personalizada para una mejor experiencia de usuario.
- **Base de Datos Relacional:** Uso de SQLite con SQLAlchemy para garantizar la integridad de los datos.

## 🛠️ Tecnologías Utilizadas
- **Backend:** Python 3, Flask
- **Base de Datos:** SQLite / Flask-SQLAlchemy
- **Frontend:** HTML5, CSS3, Jinja2

## 🔧 Instalación y Ejecución Local

1. Instalar dependencias:
   ```bash
   pip install flask flask-sqlalchemy
Ejecutar la aplicación:
Bash
python app.py

Abrir en el navegador: http://127.0.0.1:5000