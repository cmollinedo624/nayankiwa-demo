import sqlite3
from pathlib import Path
import math
from contextvars import ContextVar
RUTA = ContextVar('ruta', default=Path(__file__).with_name('demo.db'))
def conectar():
    c=sqlite3.connect(RUTA.get())
    c.row_factory=sqlite3.Row
    return c

def iniciar():
    with conectar() as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS producto(id INTEGER PRIMARY KEY,nombre TEXT UNIQUE COLLATE NOCASE,stock REAL,costo REAL,precio REAL);
        CREATE TABLE IF NOT EXISTS operacion(id INTEGER PRIMARY KEY,fecha TEXT DEFAULT (datetime('now','localtime')),tipo TEXT,producto TEXT,cantidad REAL,importe REAL,costo REAL,nota TEXT);
        CREATE TABLE IF NOT EXISTS config(id INTEGER PRIMARY KEY,efectivo REAL);''')
        if not c.execute('SELECT 1 FROM config').fetchone():
            c.execute('INSERT INTO config VALUES(1,1000)')
            c.executemany('INSERT INTO producto(nombre,stock,costo,precio) VALUES(?,?,?,?)',[('Poleras',20,25,40),('Pantalones',10,60,90),('Medias',30,5,10),('Chamarras',5,100,150)])

            c.executemany("INSERT INTO operacion(fecha,tipo,producto,cantidad,importe,costo,nota) VALUES(datetime('now',?),?,?,?,?,?,?)", [('-4 days','VENTA','Poleras',4,160,100,'Ejemplo'),('-3 days','VENTA','Medias',5,50,25,'Ejemplo'),('-2 days','COMPRA','Pantalones',2,120,0,'Ejemplo'),('-1 days','VENTA','Pantalones',3,270,180,'Ejemplo'),('-1 days','GASTO','',1,35,0,'Transporte de ejemplo')])
            c.execute("UPDATE producto SET stock=stock-4 WHERE nombre='Poleras'")
            c.execute("UPDATE producto SET stock=stock-5 WHERE nombre='Medias'")
            c.execute("UPDATE producto SET stock=stock-1 WHERE nombre='Pantalones'")

def productos():
    with conectar() as c: return [dict(r) for r in c.execute('SELECT * FROM producto ORDER BY nombre')]
def historial():
    with conectar() as c: return [dict(r) for r in c.execute('SELECT * FROM operacion ORDER BY id DESC')]
def efectivo(c):
    return round(c.execute('SELECT efectivo FROM config').fetchone()[0]+c.execute("SELECT COALESCE(SUM(CASE WHEN tipo='VENTA' THEN importe ELSE -importe END),0) FROM operacion").fetchone()[0],2)
def resumen():
    with conectar() as c:
        e=efectivo(c)
    p=productos(); h=historial()
    ventas=sum(r['importe'] for r in h if r['tipo']=='VENTA'); costo=sum(r['costo'] for r in h if r['tipo']=='VENTA'); gastos=sum(r['importe'] for r in h if r['tipo']=='GASTO')
    return dict(efectivo=e,inventario=sum(r['stock']*r['costo'] for r in p),ventas=ventas,costo=costo,gastos=gastos,ganancia=ventas-costo-gastos,potencial=sum(r['stock']*(r['precio']-r['costo']) for r in p))
def nuevo(nombre,stock,costo,precio):
    if not nombre.strip() or not all(math.isfinite(x) and x>=0 for x in (stock,costo,precio)): raise ValueError('Datos incorrectos')
    with conectar() as c: c.execute('INSERT INTO producto(nombre,stock,costo,precio) VALUES(?,?,?,?)',(nombre.strip(),stock,costo,precio))
def registrar(tipo,id_producto=None,cantidad=1,precio=0,nota=''):
    if tipo not in ('COMPRA','VENTA','GASTO') or not all(math.isfinite(x) and x>0 for x in (cantidad,precio)): raise ValueError('Cantidad e importe deben ser positivos')
    importe=round(cantidad*precio,2)
    if importe<=0: raise ValueError('Importe insuficiente')
    with conectar() as c:
        c.execute('BEGIN IMMEDIATE')
        if tipo!='VENTA' and importe>efectivo(c): raise ValueError('Efectivo insuficiente')
        nombre=''; costo=0
        if tipo!='GASTO':
            p=c.execute('SELECT * FROM producto WHERE id=?',(id_producto,)).fetchone()
            if p is None: raise ValueError('Producto no encontrado')
            nombre=p['nombre']; stock=p['stock']
            if tipo=='VENTA':
                if cantidad>stock: raise ValueError('Stock insuficiente')
                costo=cantidad*p['costo']; c.execute('UPDATE producto SET stock=? WHERE id=?',(stock-cantidad,id_producto))
            else:
                promedio=(stock*p['costo']+importe)/(stock+cantidad)
                c.execute('UPDATE producto SET stock=?,costo=? WHERE id=?',(stock+cantidad,promedio,id_producto))
        elif not nota.strip(): raise ValueError('Describe el gasto')
        c.execute('INSERT INTO operacion(tipo,producto,cantidad,importe,costo,nota) VALUES(?,?,?,?,?,?)',(tipo,nombre,cantidad,importe,costo,nota))
