"""ZeroWaste AI · panel semanal de ventas e inventario."""
from pathlib import Path
from hashlib import sha256
from html import escape
from decimal import DecimalException
import math
import streamlit as st
import pandas as pd
import altair as alt
import conexion_web as zw
from simulador import simular_escenario

st.set_page_config(page_title="ZeroWaste AI · Inventario", page_icon="🌱", layout="wide")
st.markdown("""<style>
.block-container{padding-top:4.1rem;max-width:1380px;padding-bottom:3rem}
[data-testid=stSidebar]{border-right:1px solid #dce6e1}
[data-testid=stSidebar] .stMainBlockContainer{padding-top:1rem}
[data-testid=stMetric], [data-testid=stVerticalBlockBorderWrapper]{background:white;border-radius:17px}
[data-testid=stMetric]{padding:16px 19px;border:1px solid #dce6e1}
[data-testid=stMetricValue]{font-size:clamp(1.25rem,2vw,2.2rem);font-weight:650;letter-spacing:-.03em}
.brand{font-size:23px;letter-spacing:-1px;font-weight:760;margin-bottom:12px}
.brand b{color:#008168}
.hero{background:radial-gradient(circle at 95% 130%,#226754 0 18%,transparent 18.2% 23%,#215e50 23.2% 30%,transparent 30.2%),#103f37;border-radius:21px;padding:22px 29px;margin-bottom:14px;color:white}
.over{font-size:11px;font-weight:700;letter-spacing:1.7px;color:#bce9ae}
.hero .product{font-weight:750;line-height:1.25;color:white;font-size:2.1rem;letter-spacing:-1px;padding:7px 0}
.hero span{color:#def2e9;font-size:15px}
.stTabs [role=tab]{padding:0 6px;font-weight:600}
</style>""",unsafe_allow_html=True)
S=st.session_state
base=Path(__file__).resolve().parent/'datos'
def fmt(v):
    return f"{v:.3f}".rstrip('0').rstrip('.').replace('.',',')
def stop(msg):
    S.pop('analysis',None)
    st.error(msg)
    st.stop()
def number(v):
    n=float(v.strip().replace(',','.'))
    if not math.isfinite(n) or not 0<=n<=1e10:
        raise ValueError
    return n
def reset():
    S.pop('analysis',None)
    S.pop('dialog',None)

with st.sidebar:
    st.markdown('<div class="brand">◒ &nbsp;ZeroWaste <b>AI</b></div>',unsafe_allow_html=True)
    source=st.selectbox('Historial de ventas',['Cafetería · demo','Supermercado · demo','Subir CSV o Excel'],on_change=reset)
    custom=source.startswith('Subir')
    if custom:
        file=st.file_uploader('Archivo de ventas',type=['csv','xlsx'],on_change=reset)
        st.caption('Usa Fecha, Producto, Cantidad y, si la conoces, Unidad. Incluye 84 días de ventas diarias para una primera prueba.')
        if file is None:
            st.info('Selecciona un archivo para continuar.')
            st.stop()
        token=sha256(file.getvalue()).hexdigest()+Path(file.name).suffix
        business=st.selectbox('Establecimiento',['Cafetería','Panadería','Supermercado','Restaurante','Tienda','Fabricante'],on_change=reset)
    else:
        business=source.split(' ·')[0]
        file=base/('cafeteria.xlsx' if business=='Cafetería' else 'supermercado_84_dias.xlsx')
        token=source
    action={'Panadería':'producir','Supermercado':'reponer','Tienda':'reponer','Fabricante':'fabricar'}.get(business,'preparar')
    try:
        if S.get('source_id')!=token:
            S.loaded=zw.cargar(file)
            S.source_id=token
        sales,units=S.loaded
    except Exception as error:
        stop(str(error) if isinstance(error,ValueError) else 'No se pudo leer el archivo. Revisa el formato y las columnas.')
    names=sorted(sales.article.unique())
    if not names:
        stop('El archivo no contiene ventas válidas.')
    default='MUFFIN' if business=='Cafetería' else 'ARROZ'
    prod=st.selectbox('Producto',names,index=names.index(default) if default in names else 0,key='prod'+token,on_change=reset)
    key=token+business+prod
    try:
        u=zw.medida_archivo(prod,units)
    except ValueError as error:
        stop(str(error))
    if u is None:
        u=st.selectbox('Medida del historial',['unidades','kg','L'],index=None if custom else {'ARROZ':1,'LECHE':2}.get(prod,0),key='measure'+key,on_change=reset)
        st.caption('Confirma la medida original. No se convierten cantidades.')
        if not u:
            st.stop()
    else:
        st.caption('Medida del archivo · '+u)
    key+=u
    warning=zw.advertencia(prod,u)
    confirmed=False
    if warning:
        st.warning(warning)
        confirmed=st.checkbox('Confirmo la medida del historial',key='confirm'+key,on_change=reset)
        if not confirmed:
            st.stop()
    cost0,stock0={'MUFFIN':('0,75','20'),'ARROZ':('1,25','100,5'),'LIMONADA':('0,80','10,5')}.get(prod,('1','0'))
    st.divider()
    st.markdown('**Datos del negocio**')
    c=st.text_input('Costo por '+('unidad' if u=='unidades' else u)+' (USD)','' if custom else cost0,key='c'+key,on_change=reset)
    i=st.text_input('Inventario disponible ('+u+')','' if custom else stock0,key='i'+key,on_change=reset)
    st.caption('Sin separadores de miles. Usa coma o punto decimal.')
    run=st.button('Analizar semana',type='primary',width='stretch')
    st.caption(f'{len(sales):,} registros · {len(names)} productos' if len(names)>1 else f'{len(sales)} registros · 1 producto')
    if not custom:
        st.caption('Datos simulados para demostración.')
        st.download_button('Descargar Excel de ejemplo',file.read_bytes(),file.name,width='stretch')

if run or ('first' not in S and not custom):
    S.first=True
    reset()
    try:
        cost,stock=number(c),number(i)
    except ValueError:
        stop('Introduce costo e inventario no negativos, sin símbolos ni separadores de miles.')
    try:
        with st.spinner('Comparando los tres métodos de predicción…'):
            S.analysis=zw.iniciar(sales,units,prod,u,cost,stock,business,action,confirmar=confirmed)
        S.dialog=[]
    except (ValueError,DecimalException,RuntimeError,OverflowError) as e:
        stop(str(e))
if 'analysis' not in S:
    st.title(str(prod).title())
    st.info('Revisa los datos de la barra lateral y pulsa «Analizar semana».')
    st.stop()
session=S.analysis
r=session['resultado']
plan=session['plan']
stock=session['inventario']
cost=session['costo']
total=r['total']
need=plan['total_produccion']
counts=pd.DataFrame(plan['plan'])
dates=counts.fecha
period=f'{dates.iloc[0]} — {dates.iloc[-1]}'
label=action.capitalize()
risk=simular_escenario(total,0,cost,stock,u)
headline=f'Se recomienda {action} {fmt(need)} {u} durante el periodo.' if need else f'El inventario cubre la demanda prevista. Excedente estimado de {fmt(risk["excedentes"])} {u}.'
st.markdown(f'<div class="hero"><div class="over">{business.upper()} &nbsp; / &nbsp; {period}</div><div class="product">{escape(prod.title())}</div><span>{headline}</span></div>',unsafe_allow_html=True)
def metrics(items):
    for col,(name,v) in zip(st.columns(len(items)),items):
        col.metric(name,v)
metrics([('Demanda semanal',fmt(total)+' '+u),('Inventario inicial',fmt(stock)+' '+u),('Por '+action,fmt(need)+' '+u),('Costo en riesgo',f'${risk["costo_riesgo"]:.2f}')])
overview,day,sim,chat=st.tabs(['Resumen','Plan diario','Simulador','Asistente IA'])
with overview:
    left,right=st.columns([1.8,1])
    with left.container(border=True):
        st.subheader('Demanda diaria')
        st.caption('Del día posterior a la última venta en adelante · '+u)
        plot=counts.assign(Día=counts.dia.str[:3],Cantidad=counts.demanda)
        graph=alt.Chart(plot).mark_bar(cornerRadiusTopLeft=6,cornerRadiusTopRight=6,size=32).encode(
            x=alt.X('Día:N',sort=None,title=None,axis=alt.Axis(labelAngle=0)),
            y=alt.Y('Cantidad:Q',title=None,scale=alt.Scale(zero=True)),
            color=alt.condition(alt.datum.Cantidad==float(plot.Cantidad.max()),alt.value('#df942c'),alt.value('#00816b')),
            tooltip=[alt.Tooltip('fecha:N',title='Fecha'),alt.Tooltip('Cantidad:Q',title='Demanda en '+u),alt.Tooltip('produccion:Q',title=label)])
        st.altair_chart(graph.properties(height=218).configure_view(strokeWidth=0),width='stretch')
        st.caption('En ámbar se destaca la demanda máxima.')
    with right.container(border=True):
        st.subheader('Método elegido')
        methods={'Original':'Prophet original','Ajustado':'Prophet ajustado','Semanal':'Referencia semanal'}
        st.markdown('**'+methods[r['metodo']]+'**')
        st.caption(f'Error absoluto medio en {r["dias_evaluados"]} días históricos ({u}/día)')
        for name,error in r['errores'].items():
            a,b=st.columns([3,1])
            a.write(methods[name])
            b.write(f'{error:.3f}')
        st.caption('Se elige el menor error disponible. Un error histórico bajo no garantiza ventas futuras.')
    st.caption('El cálculo supone que las existencias siguen vigentes. El costo en riesgo solo considera el excedente del inventario inicial.')
with day:
    st.subheader('Plan semanal · '+u)
    daily=counts.rename(columns=dict(dia='Día',fecha='Fecha',demanda='Demanda',inventario_utilizado='Stock usado',produccion=label,inventario_restante='Stock restante'))
    st.dataframe(daily,hide_index=True,width='stretch')
    st.caption(f'Total por {action} · {fmt(need)} {u}. Verifica caducidad y tiempos de entrega antes de aplicar el plan.')
    st.download_button('Descargar plan CSV',daily.assign(Medida=u).to_csv(index=False,sep=';',decimal=',').encode('utf-8-sig'),'plan_semanal.csv')
    st.download_button('Descargar informe TXT',session['informe'].encode('utf-8-sig'),'informe.txt')
with sim:
    st.subheader('¿Qué pasaría si cambias la cantidad?')
    q=st.text_input(f'Cantidad adicional por {action} ({u})',fmt(need),key='q'+key+c+'|'+i)
    try:
        number(q)
        trial=simular_escenario(total,q,cost,stock,u)
        metrics([('Disponible',fmt(trial['disponibles'])+' '+u),('Sobrarían',fmt(trial['excedentes'])+' '+u),('Faltarían',fmt(trial['faltantes'])+' '+u),('Costo en riesgo',f'${trial["costo_riesgo"]:.2f}')])
        st.caption('Esta simulación conserva el inventario original. El excedente todavía puede venderse o recuperarse.')
    except (ValueError,DecimalException) as e:
        st.error('Revisa la cantidad. Usa valores no negativos y piezas enteras para unidades.')
with chat:
    st.html("""<style>
    .zw-msg{font:inherit;font-size:.96rem;line-height:1.38;white-space:pre-wrap;
            overflow-wrap:anywhere;padding:7px 12px;border-radius:12px;
            color:#153a34;width:fit-content;max-width:94%;margin:2px 0}
    .zw-in{background:#deefe6;margin-left:auto;border-bottom-right-radius:3px}
    .zw-out{background:white;border:1px solid #dae6df;border-bottom-left-radius:3px}
    .zw-tag{font-weight:700;color:#006c56;font-size:.84rem;margin-right:8px}
    .zw-title{font-size:1.14rem;font-weight:700;line-height:1.3}
    .zw-note{font-size:.85rem;color:#526962}
    </style>""")
    st.html(f'<div class="zw-title">Consulta sobre {escape(prod.title())}</div>'
            '<div class="zw-note">Simulaciones con Python · Preguntas abiertas con Ollama y Qwen</div>')

    def mensaje(role,texto):
        estilo,autor=('zw-in','Tú') if role=='user' else ('zw-out','ZeroWaste')
        st.html(f'<div class="zw-msg {estilo}"><span class="zw-tag">{autor}</span>{escape(str(texto))}</div>')

    with st.container(gap=None):
        historial=st.container(key='mensajes',gap=None,border=False,
                               height=320 if len(S.dialog)>=4 else 'content',autoscroll=True)
        with historial:
            for role,msg in S.dialog:
                mensaje(role,msg)
        prompt=st.chat_input('Escribe tu pregunta…',max_chars=600)
        if prompt and prompt.strip():
            with historial:
                mensaje('user',prompt)
                with st.spinner('Consultando…'):
                    try:
                        answer=zw.preguntar(session,prompt)
                    except (ValueError,OverflowError,DecimalException):
                        answer='Revisa la cantidad y la medida de tu consulta.'
                mensaje('assistant',answer)
                S.dialog.extend([('user',prompt),('assistant',answer)])
