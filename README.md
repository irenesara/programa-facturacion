# Programa de Facturación para Autónomos (versión antigua)

> ## ⭐ Hay una versión nueva
> Este repositorio guarda la **primera versión** del programa. La versión actual, con más funciones y lista para descargar **sin instalar nada**, está aquí:
>
> 👉 **Descarga:** https://irenesara.github.io/facturacion/
> 👉 **Código:** https://github.com/irenesara/facturacion
>
> La versión nueva añade: número de factura editable, pestaña de **Ingresos** con el IVA separado por tipos, **Gastos** que se rellenan solos leyendo el PDF, hoja de **Cuentas** por trimestre con exportación a Excel, y versiones para **Windows y Mac**.

---

Aplicación de escritorio en Python para gestionar la facturación de autónomos y pequeños negocios. Funciona en Windows (y, con Python instalado, también en Mac y Linux).

## 🚀 Cómo usar esta versión

### 1. Descargar el código
Pulsa el botón verde **Code → Download ZIP** y descomprime el archivo (clic derecho → *Extraer todo*).

### 2. Instalar Python (solo la primera vez)
Descárgalo de [python.org](https://www.python.org/downloads/) e instálalo.
En Windows, **marca la casilla «Add Python to PATH»** durante la instalación.

### 3. Instalar las librerías (solo la primera vez)
Abre la carpeta descomprimida, escribe `cmd` en la barra de la dirección y pulsa Enter. En la ventana negra escribe:
```bash
pip install reportlab pillow
```

### 4. Abrir el programa
- **Windows:** doble clic en `Iniciar_Facturacion.bat`.
  Si quieres un acceso directo en el Escritorio, ejecuta una vez `python crear_acceso_directo.py`.
- **Mac / Linux:** en el Terminal, dentro de la carpeta: `python3 main.py`

La primera vez se abre la ventana **Mis datos** para que pongas tu nombre, NIF y dirección. Tus datos se guardan en tu ordenador, en `Documentos/Facturación`.

---

## 💼 Qué incluye esta versión

- **Primer arranque asistido:** si no hay datos del emisor, se abre *Mis datos* para rellenar nombre, NIF y dirección.
- **Clientes:** carpeta en disco por cliente (`Documentos/Facturación/Clientes/<nombre>/`), orden alfabético sin distinguir mayúsculas ni tildes y apertura de la carpeta con un clic.
- **Autocompletado:** al escribir el cliente o el concepto aparecen coincidencias anteriores; los conceptos proponen su último precio e IVA y se guardan solos en *Conceptos guardados*. Un cliente nuevo escrito en la factura se crea automáticamente.
- **Facturas:**
  - Retención IRPF activada para empresas y desactivada para particulares.
  - Líneas libres o del catálogo, reordenables, con recálculo en tiempo real de bases, IVA por tipo, retención y total.
  - Al emitir se asigna el número correlativo (`AAAA-NNNN`) y se crea el PDF en la carpeta del cliente. Una factura emitida no se puede modificar ni borrar.
  - Las fechas de un mismo año no pueden ir hacia atrás.
  - Estados: borrador → emitida → cobrada (con fecha de cobro y opción de deshacerlo).
- **Resumen trimestral:** base, IVA repercutido desglosado por tipo, retenciones y total facturado.
- **PDF:** formato A4 con logotipo, datos fiscales, desglose de impuestos, IBAN y notas.

> ⚠️ Este programa no está adaptado a VERI\*FACTU. Los cálculos son orientativos: revísalos con tu gestoría. Se ofrece tal cual, sin garantía.

---

## 🧪 Pruebas automáticas
```bash
python -m unittest
```

## 📂 Estructura
```
├── main.py                  # Punto de entrada
├── requirements.txt         # Librerías necesarias
├── Iniciar_Facturacion.bat  # Lanzador para Windows
├── crear_acceso_directo.py  # Crea el acceso directo en el Escritorio
├── app/
│   ├── config.py            # Carpeta de datos y configuración
│   ├── db.py                # Base de datos SQLite
│   ├── models.py            # Emisor, Cliente, Producto, Factura, LineaFactura
│   ├── calculos.py          # Bases, IVA e IRPF con Decimal y formato español
│   ├── numeracion.py        # Numeración correlativa AAAA-NNNN
│   ├── carpetas.py          # Carpetas de clientes en disco
│   ├── pdf.py               # PDF de la factura (ReportLab)
│   └── ui/                  # Ventanas: principal, mis datos, clientes, conceptos y facturas
└── tests/                   # Pruebas automáticas
```
