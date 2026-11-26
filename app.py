import streamlit as st
import pandas as pd
import re
import base64
from pathlib import Path
import unicodedata
import modelo as m
import tempfile
import uuid
st.set_page_config(page_title='NAYANKIWA | Demo',page_icon=str(Path(__file__).with_name('logo.jpeg')),layout='wide')
if 'demo_id' not in st.session_state:
    st.session_state.demo_id = uuid.uuid4().hex
m.RUTA.set(Path(tempfile.gettempdir()) / ('nayankiwa_' + st.session_state.demo_id + '.db'))
m.iniciar()
def bs(n): return f'Bs {n:,.2f}'
def normal(s): return ''.join(c for c in unicodedata.normalize('NFD',s.lower()) if unicodedata.category(c)!='Mn')
BASE=Path(__file__).parent
tejido=base64.b64encode((BASE/'aguayo.jpg').read_bytes()).decode()
st.markdown("""<style>
.block-container {padding-top: 1.5rem; padding-bottom: 1.5rem; max-width: 1250px;}
[data-testid="stSidebar"] {background-image: linear-gradient(rgba(38,18,34,.72),rgba(38,18,34,.72)),url(data:image/jpeg;base64,TEJIDO);background-size:cover;}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"], [data-testid="stSidebar"] label, [data-testid="stSidebar"] label p {color:#fff !important;}
[data-testid="stSidebar"] [role="radiogroup"] {background:rgba(35,18,35,.72);padding:12px;border-radius:12px;gap:8px;}
[data-testid="stSidebar"] [data-testid="stImage"] img {border-radius:18px;}
[data-testid="stMetric"] {background:#fff8f0;border:1px solid #ead9ca;border-radius:12px;padding:12px;color:#342336;}
[data-testid="stMetric"] label,[data-testid="stMetric"] [data-testid="stMetricValue"] {color:#342336;}
[data-testid="stVerticalBlock"] {gap:.7rem;}
h1,h2,h3 {padding-top:.2rem!important;padding-bottom:.3rem!important;}
.stButton button {border-radius:10px;}
</style>""".replace('TEJIDO',tejido),unsafe_allow_html=True)
with st.sidebar:
    st.image(str(BASE/'logo.jpeg'),width=110)
    st.markdown('### NAYANKIWA')
    st.caption('Ropitas María · El Alto')
    op=st.radio('Menú principal',['Mi asistente','Resumen','Productos','Compras','Ventas','Gastos','Recomendaciones'],format_func=lambda x: {'Mi asistente':'💬 Mi asistente','Resumen':'📊 Resumen del negocio','Productos':'📦 Mis productos','Compras':'🛒 Mis compras','Ventas':'💵 Mis ventas','Gastos':'🧾 Mis gastos','Recomendaciones':'💡 Recomendaciones'}[x])
    st.caption('Versión demostrativa · Datos ficticios')
a,b=st.columns([1,8],vertical_alignment='center')
with a: st.image(str(BASE/'logo.jpeg'),width=78)
with b:
    st.title('NAYANKIWA')
    st.caption('Tu asistente de gestión comercial · Ropitas María')
st.caption('Demostración individual por sesión. Utiliza solamente datos ficticios.')
r=m.resumen(); ps=m.productos()
if op=='Resumen':
    st.header('¿Cómo va mi negocio?')
    for col,(label,key) in zip(st.columns(4),[('Efectivo','efectivo'),('Inventario','inventario'),('Ventas','ventas'),('Resultado neto registrado','ganancia')]): col.metric(label,bs(r[key]))
    st.caption('Resultado = ventas − costo de mercadería vendida − gastos registrados. No incluye obligaciones no registradas.')
    st.subheader('Valor de mercadería por producto')
    if ps: st.bar_chart(pd.DataFrame([{'Producto':p['nombre'],'Valor (Bs)':p['stock']*p['costo']} for p in ps]).set_index('Producto'))
    h = pd.DataFrame(m.historial())
    a,b = st.columns(2)
    with a:
        st.subheader('Ingresos y egresos registrados')
        st.bar_chart(pd.DataFrame({'Concepto':['Ventas','Compras','Gastos'],'Bs':[r['ventas'],sum(x['importe'] for x in m.historial() if x['tipo']=='COMPRA'),r['gastos']]}).set_index('Concepto'))
    with b:
        st.subheader('Resultado económico')
        st.bar_chart(pd.DataFrame({'Concepto':['Ventas','Costo de ventas','Gastos','Resultado neto'],'Bs':[r['ventas'],r['costo'],r['gastos'],r['ganancia']]}).set_index('Concepto'))
    a,b=st.columns(2)
    with a:
        st.subheader('Existencias por producto')
        st.bar_chart(pd.DataFrame(ps).set_index('nombre')['stock'])
    with b:
        st.subheader('Ganancia potencial por producto')
        st.bar_chart(pd.DataFrame([{'Producto':p['nombre'],'Bs':p['stock']*(p['precio']-p['costo'])} for p in ps]).set_index('Producto'))
    st.subheader('Evolución diaria de ventas y egresos')
    if not h.empty:
        h['Día']=pd.to_datetime(h['fecha']).dt.date
        st.line_chart(h.pivot_table(index='Día',columns='tipo',values='importe',aggfunc='sum',fill_value=0))
    else: st.info('Registra operaciones para visualizar la evolución.')
    st.subheader('Historial de operaciones'); st.dataframe(pd.DataFrame(m.historial()),hide_index=True)
elif op=='Productos':
    st.header('Mis productos')
    st.dataframe(pd.DataFrame(ps).rename(columns={'nombre':'Producto','stock':'Existencias','costo':'Costo promedio','precio':'Precio de venta'}).drop(columns=['id']),hide_index=True)
    with st.form('nuevo'):
        a,b,c,d=st.columns([2,1,1,1]); nombre=a.text_input('Nombre'); stock=b.number_input('Cantidad inicial',min_value=0.0); costo=c.number_input('Costo unitario',min_value=0.0); precio=d.number_input('Precio de venta',min_value=0.0)
        if st.form_submit_button('Guardar producto'):
            try: m.nuevo(nombre,stock,costo,precio); st.rerun()
            except Exception as e: st.error(str(e))
    st.caption('El inventario inicial representa bienes ya existentes, no una compra nueva.')
elif op in ('Compras','Ventas','Gastos'):
    tipo={'Compras':'COMPRA','Ventas':'VENTA','Gastos':'GASTO'}[op]; st.header('Mis '+op.lower()); st.metric('Efectivo disponible',bs(r['efectivo']))
    p=None; q=1.0
    a,b,c=st.columns([2,1,1])
    if tipo!='GASTO':
        p=a.selectbox('Producto',ps,format_func=lambda x:x['nombre']); a.caption(f"Existencias: {p['stock']:g} · Costo promedio: {bs(p['costo'])}")
        q=b.number_input('Cantidad',min_value=0.0,value=1.0)
    precio=c.number_input('Importe del gasto' if tipo=='GASTO' else 'Precio unitario (Bs)',min_value=0.0,value=float(p['precio'] if tipo=='VENTA' else p['costo'] if p else 0),key=f'precio_{tipo}_{p["id"] if p else 0}')
    a,b=st.columns([3,1]); nota=a.text_input('Descripción / observación'); b.metric('Total',bs(q*precio))
    if st.button('Confirmar registro',type='primary'):
        try: m.registrar(tipo,p['id'] if p else None,q,precio,nota); st.session_state.aviso='Operación registrada'; st.rerun()
        except Exception as e: st.error(str(e))
    if 'aviso' in st.session_state: st.success(st.session_state.pop('aviso'))
    st.dataframe(pd.DataFrame([x for x in m.historial() if x['tipo']==tipo]),hide_index=True)
elif op=='Mi asistente':
    st.header('Hola, casera. ¿En qué te ayudo?'); st.caption('Demostración por reglas, no LLM. Entiende consultas y formatos limitados.')
    st.markdown('**Prueba:** ¿Cuánto dinero tengo? · ¿Cuántas poleras tengo? · ¿Cuánto gané? · Vendí 8 poleras a 40 · Compré 10 poleras a 30 · Gasté 20 en transporte')
    if 'chat' not in st.session_state: st.session_state.chat=[]
    for rol,msg in st.session_state.chat:
        with st.chat_message(rol,avatar=str(BASE/'logo.jpeg') if rol=='assistant' else None): st.write(msg)
    pendiente=st.session_state.get('pendiente')
    if pendiente:
        st.warning(f"Confirma: {pendiente['tipo']} · {pendiente['cantidad']:g} × {bs(pendiente['precio'])} · {pendiente['nota']}")
        a,b=st.columns(2)
        if a.button('Confirmar operación'):
            try: m.registrar(**pendiente); msg='Operación registrada. Efectivo actual: '+bs(m.resumen()['efectivo'])
            except Exception as e: msg=str(e)
            st.session_state.chat.append(('assistant',msg)); st.session_state.pop('pendiente'); st.rerun()
        if b.button('Cancelar'): st.session_state.pop('pendiente'); st.rerun()
    texto=st.chat_input('Escribe tu consulta',disabled=bool(pendiente))
    if texto:
        t=normal(texto).strip(); p=next((p for p in ps if normal(p['nombre']) in t),None); msg='No comprendí la consulta. Prueba uno de los ejemplos.'
        match=re.fullmatch(r'(compre|vendi)\s+(\d+(?:[.,]\d+)?)\s+(.+?)\s+a\s+(\d+(?:[.,]\d+)?)(?:\s*(?:bs|bolivianos))?[.!]?',t)
        gasto=re.fullmatch(r'gaste\s+(\d+(?:[.,]\d+)?)\s+en\s+(.+)',t)
        if match and p and normal(p['nombre'])==match[3]:
            st.session_state.pendiente=dict(tipo='COMPRA' if match[1]=='compre' else 'VENTA',id_producto=p['id'],cantidad=float(match[2].replace(',','.')),precio=float(match[4].replace(',','.')),nota=p['nombre']); msg='Revisa los datos antes de confirmar.'
        elif gasto:
            st.session_state.pendiente=dict(tipo='GASTO',cantidad=1,precio=float(gasto[1].replace(',','.')),nota=gasto[2]); msg='Revisa el gasto antes de confirmar.'
        elif any(x in t for x in ['gane','ganancia','utilidad']): msg='Tu resultado neto registrado es '+bs(r['ganancia'])
        elif any(x in t for x in ['dinero','efectivo','saldo']): msg='Tienes disponible '+bs(r['efectivo'])
        elif p: msg=f"Tienes {p['stock']:g} de {p['nombre']}. Costo promedio: {bs(p['costo'])}. Precio de venta: {bs(p['precio'])}."
        elif 'inventario' in t: msg='Tu inventario vale '+bs(r['inventario'])
        st.session_state.chat.extend([('user',texto),('assistant',msg)]); st.rerun()
elif op=='Recomendaciones':
    st.header('Ideas para mejorar tu negocio'); st.caption('Reglas ilustrativas, no pronóstico de demanda.')
    for p in ps:
        if p['stock']<=5: st.warning(f"{p['nombre']}: existencias bajas según umbral demostrativo de 5 unidades. Revisa la demanda antes de comprar.")
        if p['precio']<=p['costo']: st.warning(f"{p['nombre']}: precio sin margen positivo.")
    st.metric('Ganancia bruta potencial del inventario',bs(r['potencial']))
    st.subheader('Simular una reposición'); a,b,c=st.columns(3); p=a.selectbox('Producto',ps,format_func=lambda x:x['nombre']); presupuesto=b.number_input('Presupuesto (Bs)',min_value=0.0,value=max(0.0,r['efectivo'])); costo=c.number_input('Costo de reposición',min_value=0.01,value=max(.01,p['costo'])); st.write(f'Puedes adquirir hasta {int(min(presupuesto,max(0,r["efectivo"]))/costo)} unidades enteras con ese presupuesto y efectivo disponible. No considera demanda.')
