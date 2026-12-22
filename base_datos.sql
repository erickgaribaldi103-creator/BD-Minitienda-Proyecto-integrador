-- MiniTienda | Bases de Datos II (UDAX)
-- Instalacion inicial en MySQL 8.0.16 o superior / MySQL 8.4.
-- Ejecutar con una cuenta administradora. No elimina bases existentes.
-- Si minitienda o minitienda_app ya existen, detenerse y revisar antes de ejecutar.

CREATE DATABASE minitienda
    CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE minitienda;

CREATE TABLE productos (
    id INT AUTO_INCREMENT PRIMARY KEY,
    nombre VARCHAR(120) NOT NULL,
    precio DECIMAL(10, 2) NOT NULL,
    stock INT NOT NULL,
    CONSTRAINT chk_precio CHECK (precio >= 0),
    CONSTRAINT chk_stock CHECK (stock >= 0),
    INDEX idx_productos_nombre (nombre)
) ENGINE = InnoDB;

CREATE TABLE ventas (
    id INT AUTO_INCREMENT PRIMARY KEY,
    producto_id INT NOT NULL,
    cantidad INT NOT NULL,
    fecha DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_cantidad CHECK (cantidad > 0),
    CONSTRAINT fk_ventas_producto FOREIGN KEY (producto_id)
        REFERENCES productos(id),
    INDEX idx_ventas_producto (producto_id),
    INDEX idx_ventas_fecha (fecha)
) ENGINE = InnoDB;

DELIMITER $$

-- La validacion se ejecuta incluso si se modifica el stock fuera del procedimiento.
CREATE TRIGGER trg_stock_no_negativo
BEFORE UPDATE ON productos
FOR EACH ROW
BEGIN
    IF NEW.stock < 0 THEN
        SIGNAL SQLSTATE '45000'
            SET MESSAGE_TEXT = 'Stock insuficiente: venta cancelada';
    END IF;
END$$

-- El llamador (Python) controla la transaccion completa.
-- UPDATE bloquea la fila y usa el stock vigente, no una lectura previa.
-- Si el stock resultante es negativo, el trigger cancela el UPDATE.
CREATE PROCEDURE registrar_venta(IN p_producto_id INT, IN p_cantidad INT)
SQL SECURITY INVOKER
MODIFIES SQL DATA
BEGIN
    IF p_producto_id IS NULL OR p_producto_id <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'ID de producto invalido';
    END IF;
    IF p_cantidad IS NULL OR p_cantidad <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'La cantidad debe ser positiva';
    END IF;

    UPDATE productos
    SET stock = stock - p_cantidad
    WHERE id = p_producto_id;

    IF ROW_COUNT() = 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Producto inexistente';
    END IF;

    INSERT INTO ventas (producto_id, cantidad)
    VALUES (p_producto_id, p_cantidad);
END$$

DELIMITER ;

-- Datos ficticios para las pruebas del menu.
INSERT INTO productos (nombre, precio, stock) VALUES
    ('Cuaderno', 45.00, 20),
    ('Lapiz', 8.50, 50),
    ('Pluma azul', 15.00, 30),
    ('Borrador', 10.00, 25),
    ('Regla', 18.00, 15),
    ('Mochila', 350.00, 8),
    ('Calculadora', 180.00, 10),
    ('Marcador', 22.00, 12),
    ('Carpeta', 35.00, 16),
    ('Tijeras', 40.00, 10),
    ('Pegamento', 25.00, 14),
    ('Papel bond', 95.00, 5);

-- Cambiar la contrasena de ejemplo ANTES de ejecutar este archivo.
CREATE USER 'minitienda_app'@'localhost'
   IDENTIFIED BY 'MiniTienda_Lab#2026';
GRANT SELECT, INSERT, UPDATE, DELETE ON minitienda.*
    TO 'minitienda_app'@'localhost';
-- EXECUTE es indispensable para llamar al procedimiento; se limita a este objeto.
GRANT EXECUTE ON PROCEDURE minitienda.registrar_venta
    TO 'minitienda_app'@'localhost';

SHOW GRANTS FOR 'minitienda_app'@'localhost';
