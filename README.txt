MINITIENDA - Proyecto integrador de Bases de Datos II (UDAX)
===========================================================
Sistema de consola para consultar productos, registrar ventas y controlar stock.

REQUISITOS
Python 3.9 o posterior; MySQL Server 8.0.16+ (o 8.4); MySQL Workbench opcional.
Un servidor MySQL local activo en el puerto 3306. No se requiere Docker.

INSTALACION (Windows)
1. Descomprime el ZIP en una carpeta, por ejemplo D:\MiniTienda.
2. Abre base_datos.sql. Cambia la contraseña de ejemplo del CREATE USER
   por una contraseña propia y ejecuta el archivo completo en MySQL Workbench
   con una cuenta administradora (root solo para instalar). Alternativamente,
   desde CMD en la carpeta: mysql -u root -p < base_datos.sql
   (requiere que mysql esté disponible en PATH).
   Ejecuta una sola vez sobre una instalación sin una BD minitienda ni un
   usuario minitienda_app previos. Si ya existen, revisa antes de continuar;
   no borres datos existentes. El script está pensado para una BD nueva.
3. Abre CMD en la carpeta del proyecto e instala la dependencia:
      py -m pip install mysql-connector-python
4. Ejecuta:
      py minitienda.py
   Si no tienes el lanzador py, usa python en ambos comandos.
5. Escribe la contraseña del usuario minitienda_app creada en el paso 2.
   No se muestra en pantalla ni está guardada en el código Python.
   Si MySQL usa otro puerto, modifica port en la función conectar().

MENÚ
1. Ver todos los productos.
2. Buscar producto por nombre exacto (ejemplo: Cuaderno).
3. Registrar una venta (ID de producto y cantidad positiva).
4. Ver historial de ventas (JOIN entre productos y ventas).
5. Ver EXPLAIN de una consulta de búsqueda (ejemplo: Cuaderno).
6. Salir.

DISEÑO Y SEGURIDAD
- InnoDB para transacciones; claves primarias, foránea y restricciones CHECK.
- Usuario local limitado a SELECT, INSERT, UPDATE y DELETE en minitienda.
  EXECUTE únicamente sobre registrar_venta para poder invocarlo desde Python.
- El procedimiento actualiza el stock de forma atómica y registra la venta.
  El trigger BEFORE UPDATE rechaza el stock negativo mediante SIGNAL.
  El procedimiento no hace COMMIT: Python inicia y confirma/revierte la
  transacción. Si se llama desde SQL, usar START TRANSACTION y COMMIT o ROLLBACK.
- Se usan parámetros %s para evitar concatenar entradas del usuario en SQL.
- Las lecturas utilizan autocommit; la venta inicia una transacción explícita.
- EXPLAIN muestra el plan natural y, si es necesario, uno con FORCE INDEX
  para demostrar el índice. El plan forzado no implica una mejora medida.
- No hay cobros reales ni cálculo del importe histórico; el alcance es inventario.

PRUEBAS MANUALES RECOMENDADAS (con datos de instalación nueva)
A. Opción 1: comprobar 12 productos; Cuaderno (ID 1) tiene stock 20.
B. Opción 2: buscar Cuaderno; debe aparecer el producto.
C. Opción 3: ID 1, cantidad 3. Debe confirmar la venta; stock final 17.
   Opción 4: debe aparecer una venta de Cuaderno con cantidad 3.
D. Opción 3: ID 1, cantidad 18. Debe rechazar por stock insuficiente.
   Verificar que el stock siga en 17 y el historial no tenga otra venta.
E. Opción 3: ID 9999, cantidad 1. Debe rechazar producto inexistente.
F. Opción 3: ID 1, cantidad 0 (o texto). Debe rechazar la entrada.
G. Opción 5: buscar Cuaderno; revisar la columna key del resultado.
   El índice esperado es idx_productos_nombre en el plan natural o comparativo.
H. Opción 6: debe cerrar el programa normalmente.
I. Opcional, concurrencia: con stock 17 del ID 1, abre dos instancias de
   Python e intenta vender 10 unidades en ambas. Solo una debe tener éxito;
   el stock debe quedar en 7 y el historial registrar una sola venta adicional.
   Si cambiaste el stock antes de la prueba, adapta las cantidades.

Los productos son ficticios. Las pruebas anteriores describen resultados
esperados, no resultados de ejecución sobre un servidor real.
