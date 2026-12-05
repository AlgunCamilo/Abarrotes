from ..extensions import db


class Categoria(db.Model):
    __tablename__ = 'categorias'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(80), unique=True, nullable=False)
    descripcion = db.Column(db.String(200))

    productos = db.relationship('Producto', backref='categoria', lazy=True)

    def __repr__(self):
        return f'<Categoria {self.nombre}>'


class Producto(db.Model):
    __tablename__ = 'productos'

    id = db.Column(db.Integer, primary_key=True)
    nombre = db.Column(db.String(150), nullable=False)
    id_categoria = db.Column(db.Integer, db.ForeignKey('categorias.id'), nullable=False)
    unidad_base = db.Column(db.String(30), nullable=False)   # unidad, litro, kg, etc.
    precio_detal = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    precio_mayor = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    cant_min_mayor = db.Column(db.Integer, default=0)       # unidades base mínimas para precio mayor
    stock_base = db.Column(db.Integer, default=0, nullable=False)
    stock_minimo = db.Column(db.Integer, default=10, nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)

    presentaciones = db.relationship('PresentacionProducto', backref='producto',
                                     lazy=True, cascade='all, delete-orphan')
    movimientos = db.relationship('MovimientoInventario', backref='producto', lazy=True)

    @property
    def stock_bajo(self):
        return self.stock_base <= self.stock_minimo

    def __repr__(self):
        return f'<Producto {self.nombre}>'


class PresentacionProducto(db.Model):
    __tablename__ = 'presentaciones_producto'

    id = db.Column(db.Integer, primary_key=True)
    producto_id = db.Column(db.Integer, db.ForeignKey('productos.id'), nullable=False)
    nombre_presentacion = db.Column(db.String(100), nullable=False)   # "Cubeta x30", "Docena", etc.
    factor_unidades = db.Column(db.Integer, nullable=False, default=1) # unidades base por presentación
    precio_venta = db.Column(db.Numeric(12, 2), nullable=False, default=0)
    es_mayorista = db.Column(db.Boolean, default=False, nullable=False)
    activo = db.Column(db.Boolean, default=True, nullable=False)

    def __repr__(self):
        return f'<Presentacion {self.nombre_presentacion} x{self.factor_unidades}>'
