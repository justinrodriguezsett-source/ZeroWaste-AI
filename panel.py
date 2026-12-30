"""Zero Waste IA · panel semanal de ventas e inventario."""
from pathlib import Path
from hashlib import sha256
from html import escape
from decimal import DecimalException
import math
import streamlit as st
import pandas as pd
import base64
import conexion_web as zw
from simulador import simular_escenario

st.set_page_config(page_title="Zero Waste IA · Inventario", page_icon="🌱", layout="wide")
# Identidad visual local. Sin fuentes externas, scripts ni imágenes remotas.
def ilustrar(html):
    def incrustar(m):
        svg=m.group()
        cls='zfarm' if 'class="zfarm"' in svg else 'zicon'
        svg=svg.replace('<svg ', '<svg xmlns="http://www.w3.org/2000/svg" ',1)
        if cls=='zfarm':
            svg=svg.replace('</svg>', """<style>
            @keyframes giro{to{transform:rotate(360deg)}}
            @keyframes brisa{to{transform:translateX(18px)}}
            @media(prefers-reduced-motion:no-preference){
            .zblades{animation:giro 19s linear infinite;transform-origin:0 0}
            .zcloud{animation:brisa 12s ease-in-out alternate infinite}}
            </style></svg>""")
        data=base64.b64encode(svg.encode()).decode()
        return f'<img alt="" class="{cls}" src="data:image/svg+xml;base64,{data}">'
    st.html(re.sub(r'<svg .*?</svg>',incrustar,html,flags=re.S))

def icon(name):
    paths={
        'box':'M3 7l9-5 9 5v10l-9 5-9-5z M3 7l9 5 9-5M12 12v10M7 5l10 5',
        'chart':'M4 20v-6m6 6V9m6 11v-9m5 9V5M3 9l6-6 6 3 5-4',
        'calendar':'M5 5h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2V7q0-2 2-2M8 3v4m8-4v4M3 10h18M8 14h1m5 0h1m-7 3h1',
        'check':'M9 5H5v16h14V5h-4M9 3h6v4H9zM8 14l3 3 5-6',
        'money':'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M15 9q-1-1-3-1c-4 0-4 4 0 4s4 4 0 4q-2 0-3-1M12 6v2m0 8v2',
        'leaf':'M3 21l12-12M6 18C-1 5 15 7 21 3c0 11-3 20-15 15Z',
    }
    return f'<svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="{dict(box='#316dc9',chart='#007553',calendar='#008364',check='#8550c7',money='#bc6711',leaf='#086248')[name]}"  stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="{paths[name]}"/></svg>'

st.html("""<style>
.stApp{background:#f5f8f5;color:#123e33}
.block-container{padding:3.9rem 3.2% 3rem;max-width:1430px}
[data-testid=stHeader]{background:#f5f8f5}
[data-testid=stSidebar]{background:white;border-right:1px solid #deebe2}
[data-testid=stSidebarUserContent]{padding-top:0!important}
[data-testid=stSidebar] [data-testid=stVerticalBlock]{gap:.68rem}
[data-testid=stSidebar] label p{font-size:14px;font-weight:550}
[data-testid=stSidebar] [data-baseweb=select]>div,[data-testid=stSidebar] [data-baseweb=input]{background:#f6f9f7;border-radius:11px}
[data-testid=stSidebar] hr{margin:.42rem 0}
[data-testid=stSidebar] [data-testid=stCaptionContainer] p{font-size:13px;line-height:1.4}
.stApp button[kind=primary]{background:linear-gradient(115deg,#00634d,#078260);border:none;min-height:45px;box-shadow:0 5px 13px #00674520;transition:.2s}
.stApp button[kind=primary]:hover{transform:translateY(-2px);filter:brightness(1.08)}
.zbrand,.zhead,.zdate,.zeyebrow,.zline,.zlegend,.zrow{display:flex;align-items:center;gap:9px}
.zbrand{font-size:24px;letter-spacing:-1px;font-weight:780;margin-bottom:10px;white-space:nowrap}
.zbrand b{color:#008861}
.zhead,.zline,.zrow{justify-content:space-between;flex-wrap:wrap}
.zhead{font-size:clamp(23px,2vw,30px);letter-spacing:-1px;font-weight:740;line-height:1.25}
.zdate{font-weight:550;font-size:14px;letter-spacing:0;color:#31594c;background:white;border:1px solid #dce7df;padding:8px 13px;border-radius:24px}
.zdate svg{width:17px;color:#008364}
.zhero{isolation:isolate;position:relative;overflow:hidden;border-radius:23px;background:linear-gradient(110deg,#e4f7dc,#d6f4eb 65%,#a7e5dc);padding:26px 31px;min-height:184px;display:flex;align-items:center}
.zfarm{object-fit:fill;object-position:right bottom;position:absolute;right:0;bottom:0;height:100%;width:65%;max-width:690px;z-index:-2}
.zhero:before{content:"";position:absolute;inset:0;background:linear-gradient(90deg,#e4f7dc 4%,#e0f6df 39%,transparent 64%);z-index:-1}
.zcopy{max-width:58%;overflow-wrap:anywhere}
.zeyebrow{color:#086248;font-weight:710;text-transform:uppercase;letter-spacing:1.55px;font-size:12px}
.zcopy .zname{color:#073e31;font-size:clamp(36px,3.6vw,55px);padding:6px 0 9px;font-weight:750;letter-spacing:-.045em;line-height:1.08}
.zcopy p{margin:0;font-size:17px;line-height:1.45;color:#1c4e40}
.zcards{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:14px}
.zcard,.zpanel,[data-testid=stMetric]{background:white;border:1px solid #dfebe3;box-shadow:0 3px 9px #143a2905;border-radius:18px;padding:18px}
.zcard{transition:transform .2s,box-shadow .2s;animation:zwIn .45s both}
.zcard:hover{transform:translateY(-3px);box-shadow:0 8px 18px #23533810}
.zcard:nth-child(2){animation-delay:.06s}.zcard:nth-child(3){animation-delay:.12s}.zcard:nth-child(4){animation-delay:.18s}
.zlabel{display:flex;align-items:center;gap:9px;color:#3f5e55;font-weight:530;font-size:14px;line-height:1.2}
.zlabel i{display:grid;place-items:center;border-radius:11px;background:var(--tint);color:var(--ink);width:35px;height:35px;flex-shrink:0}
.znum{margin-top:9px;font-size:clamp(25px,2.2vw,34px);font-weight:740;line-height:1.2;letter-spacing:-1px;overflow-wrap:anywhere;font-variant-numeric:tabular-nums}
.znum small{font-size:15px;letter-spacing:0;color:#557168;font-weight:500}
.stTabs [role=tablist]{gap:6px;overflow-x:auto}
.stTabs [role=tab]{padding:0 15px!important;border-radius:11px 11px 0 0;transition:background .2s}
.stTabs [role=tab] p{font-size:15px;font-weight:560}
.stTabs [aria-selected=true],.stTabs [role=tab]:hover{background:#e0f3e8;color:#006e51}
.zsplit{display:grid;grid-template-columns:minmax(0,1.8fr) minmax(270px,1fr);gap:16px}
.zpanel{padding:21px 23px;min-width:0}
.ztitle{font-size:20px;font-weight:720;letter-spacing:-.45px;line-height:1.25}
.zsub,.zlegend,.zrow{color:#557168;font-size:14px;line-height:1.45}
.zsub{margin-top:5px}
.zpill{background:#fff2d8;color:#86530b;padding:5px 10px;border-radius:15px;font-size:13px;font-weight:630}
.zplot{position:relative;height:175px;margin:36px 0 28px 36px;display:flex}
.zgrid{position:absolute;width:100%;border-top:1px dashed #deebe3}
.zgrid span{position:absolute;right:101%;transform:translateY(-55%);color:#627a72;font-size:12px}
.zcolumn{position:relative;flex:1;display:flex;align-items:end;justify-content:center}
.zbar{position:relative;width:55%;max-width:54px;background:linear-gradient(#19ac82,#03795f);border-radius:8px 8px 2px 2px;animation:zwRise .8s ease-out both;transform-origin:bottom}
.zpeak{background:linear-gradient(#ffbf51,#f19924)}
.zcolumn:hover .zbar,.zcolumn:focus .zbar{filter:brightness(1.1)}
.zbar b{position:absolute;bottom:100%;left:50%;transform:translateX(-50%);font-size:13px;padding-bottom:3px}
.zcolumn small{position:absolute;top:104%;font-size:13px;color:#46665e}
.zhint{display:none;position:absolute;top:10%;z-index:3;background:#103d33;color:white;border-radius:10px;padding:9px;font-size:13px;width:max-content;pointer-events:none}
.zcolumn:hover .zhint,.zcolumn:focus .zhint{display:block}
.zcolumn:nth-last-child(7) .zhint{left:-20px}.zcolumn:last-child .zhint{right:-10px}
.zring{width:126px;aspect-ratio:1;border-radius:50%;margin:15px auto;display:grid;place-items:center;background:conic-gradient(#078461 var(--part),#e2f1e7 0);animation:zwIn .6s}
.zring b{display:grid;place-items:center;border-radius:50%;background:white;width:78%;height:78%;font-size:26px;letter-spacing:-1px}
.zlegend{gap:6px;justify-content:space-between;flex-wrap:wrap;margin:7px 0}
.zlegend b,.zrow b{color:#133d33}
.zlegend span:before{content:"";display:inline-block;width:10px;height:10px;border-radius:4px;background:#078461;margin-right:7px}
.zlegend+.zlegend span:before{background:#d5eadd}
.zrow{padding:9px 12px;border-radius:10px;margin-top:5px}
.zselected{background:#e7f7ea;color:#006644}
[data-testid=stMetricValue]{font-size:clamp(1.25rem,1.9vw,2rem);font-weight:660}
@keyframes zwRise{from{transform:scaleY(0)}to{transform:scaleY(1)}}
@keyframes zwIn{from{opacity:0;translate:0 7px}to{opacity:1;translate:0 0}}
@keyframes zwWind{to{transform:rotate(360deg)}}
@keyframes zwDrift{to{transform:translateX(18px)}}
.zblades{animation:zwWind 19s linear infinite;transform-origin:0 0}
.zcloud{animation:zwDrift 12s ease-in-out alternate infinite}
@media(max-width:1120px){.zcards{grid-template-columns:1fr 1fr;gap:9px}.zcard{padding:12px}.zsplit{grid-template-columns:1fr}.zcopy{max-width:68%}.zhero:before{background:linear-gradient(90deg,#e4f7dc 20%,#e0f6dfed 45%,transparent 90%)}}
@media(max-width:650px){.block-container{padding:3.8rem 14px 2rem}.zhero{padding:19px 18px 105px}.zfarm{width:100%;height:110px}.zcopy{max-width:100%}.zhero:before{background:linear-gradient(#e4f7dc 42%,transparent 80%)}.zcopy p{font-size:15px}.zcard{padding:11px}.zlabel{font-size:12px;gap:5px}.zlabel i{width:27px;height:27px}.zlabel img{width:17px}.znum small{font-size:12px}.zpanel{padding:16px}.zplot{margin-left:26px}.zbar b{font-size:11px}.stTabs [role=tab]{padding:0 9px!important}.zdate{font-size:13px}.zhead{gap:6px}.zbar{width:68%}}
@media(prefers-reduced-motion:reduce){.zblades,.zcloud,.zbar,.zcard,.zring{animation:none!important}.zcard:hover{transform:none}}
</style>""")
def paisaje():
    def molino(x,y,k):
        aspas=''.join(f'<path transform="rotate({a})" fill="#fffef3" d="M-2 0Q-10-20 0-53Q5-40 2 0Z"/>' for a in [0,120,240])
        return f'<g transform="translate({x} {y}) scale({k})"><path fill="#fffdf4" d="M-2 0h4l3 93h-10Z"/><g class="zblades">{aspas}</g><circle r="4" fill="#368873"/></g>'
    def arbol(x,y,k,color):
        return f'<g transform="translate({x} {y}) scale({k})"><ellipse cy="-22" rx="10" ry="23" fill="{color}"/><path d="M0 5V-31m0 19 6-9m-6 3-5-7" fill="none" stroke="#134e42" stroke-width="1.6"/></g>'
    return """<svg class="zfarm" aria-hidden="true" viewBox="0 0 650 200" preserveAspectRatio="none">
    <circle cx="426" cy="76" r="66" fill="#fff5ab" opacity=".35"/><circle cx="426" cy="76" r="48" fill="#ffda68"/>
    <g class="zcloud" fill="#fffff4" opacity=".9"><path d="M160 61q5-13 24-11c7-27 43-26 51-2q24-6 29 13Z"/><path d="M475 39q3-10 19-8q14-27 34-2q17-1 20 10Z"/><path d="M345 84q5-9 20-9q12-18 30-2q20-2 23 11Z"/></g>
    <path d="M0 149Q135 41 267 115T523 94T700 95V200H0Z" fill="#90d5ac"/>
    <path d="M0 156Q219 79 340 114Q480 157 650 69V200H0Z" fill="#57b898"/>
    <g stroke="#246d58" fill="none" stroke-width="2" stroke-linecap="round"><path d="M347 32q7-2 11 4q2-7 10-8M311 47q5-1 9 4q2-6 9-7"/></g>"""+molino(257,87,.56)+molino(313,63,.9)+"""
    <path fill="#9fd56c" d="M0 146Q205 93 382 141L650 121V200H0Z"/>
    <path fill="#318d69" d="M190 200Q476 123 650 97V200Z"/>"""+''.join(arbol(*v) for v in [(583,128,1.2,'#207554'),(607,128,1.65,'#12614c'),(635,128,1.3,'#27855a'),(404,145,.8,'#368853'),(421,145,1.1,'#247757')])+"""
    <g transform="translate(447 94)">
    <path fill="#f7cc89" d="M5 12h94v38H5Z"/><path fill="#fff3c5" d="M0 17 26-6 51 17v33H0Z"/>
    <path fill="#e9793e" d="M26-8h58l24 26H50Z"/><path fill="none" stroke="#ad4f32" stroke-width="4" d="M-5 20 26-8 54 20h54"/>
    <path fill="#245b4c" d="M16 50V27h19v23M63 26h10v12H63ZM82 26h10v12H82Z"/><circle cx="26" cy="14" r="5" fill="#d98a43"/></g>
    <path fill="#cee772" d="M0 169Q239 103 516 162L650 137V200H0Z"/>
    <path fill="#7ac04f" d="M111 200Q364 122 650 126V200Z"/>
    <path fill="#e2ef84" d="M261 200Q383 145 533 129Q410 157 323 200M395 200Q480 150 583 126Q495 155 449 200M519 200Q557 155 632 126L650 126Q597 153 577 200"/>
    <path fill="#228358" d="M0 159Q250 117 472 200H0ZM430 200Q557 140 650 151V200Z"/>
    <path fill="#0a6047" d="M0 194Q188 145 350 200H0ZM478 200Q570 162 650 174V200Z"/>
    <g fill="#115740"><path d="M612 200Q577 146 554 161Q568 190 612 200Q603 142 632 128Q643 153 612 200Q640 154 669 161V200Z"/></g>
    <path d="M592 200Q541 194 532 170Q561 160 592 200Q563 147 580 135Q602 156 592 200" fill="#42a662"/>
    <g fill="#ffe997"><circle cx="516" cy="182" r="3"/><circle cx="503" cy="188" r="2"/><circle cx="337" cy="175" r="3"/><circle cx="323" cy="178" r="2"/></g></svg>"""

from decimal import Decimal, ROUND_HALF_UP
import re
from asistente_ia import normalizar_texto

def mejorar_consulta(pregunta, historial, producto):
    from difflib import get_close_matches
    t=normalizar_texto(re.sub(r'^\s*\d+[.)]\s+', '', pregunta)).strip('¿?¡! .')
    cambios={'k':'que','q':'que','devo':'debo','produsir':'producir','produsco':'produzco','ago':'hago','bendo':'vendo','bender':'vender','mufins':'muffins','cuantoss':'cuantos','cuantass':'cuantas'}
    t=re.sub(r'\b[a-z]+\b',lambda m:cambios.get(m[0],m[0]),t)
    nombre=normalizar_texto(producto)
    def corregir(m):
        w=m[0]
        if len(w)>=5 and w not in (nombre,nombre+'s'):
            candidatos=get_close_matches(w,[nombre,nombre+'s'],n=1,cutoff=.86)
            if candidatos: return candidatos[0]
        return w
    t=re.sub(r'\b[a-z]+\b',corregir,t)
    if re.fullmatch(r'(?:y )?(?:si )?(?:hago |preparo |produzco |compro )?(?:el )?doble(?: de lo recomendado)?',t):
        return t
    if re.fullmatch(r'(?:y )?si [+-]?\d+(?:[.,]\d+)?',t) and not session.get('ultimo_escenario'):
        anterior=next((m['content'] for m in reversed(historial) if m.get('role')=='user'),'')
        a=normalizar_texto(anterior)
        if re.search(r'prepar|produc|compr',a) and not re.search(r'descuent|presupuesto|demanda.*%',a):
            return '¿Qué pasa si preparo '+t.split()[-1]+'?'
    return t


def respuesta_contextual(consulta):
    t=normalizar_texto(consulta).strip('¿?¡! .')
    ultimo=session.get('ultimo_escenario')
    if re.search(r'\bdias?\b',t) and re.search(r'menos|menor|minim|mas|mayor|maxim',t):
        columna='produccion' if re.search(r'produc|prepar|repon|fabric',t) else 'demanda'
        menor=bool(re.search(r'menos|menor|minim',t))
        valor=counts[columna].min() if menor else counts[columna].max()
        filas=counts.loc[counts[columna]==valor]
        dias='; '.join(f"{f.dia} ({f.fecha})" for f in filas.itertuples())
        concepto='cantidad por '+action if columna=='produccion' else 'demanda estimada'
        return f"{'Menor' if menor else 'Mayor'} {concepto}: {dias}, con {cantidad(valor)}."
    doble=re.fullmatch(r'(?:y )?(?:si )?(?:hago |preparo |produzco |compro )?(?:el )?doble(?: de lo recomendado)?',t)
    if doble and 'recomendado' not in t:
        return '¿Te refieres al doble de la última cantidad simulada o al doble de lo recomendado? Escribe «doble de la última cantidad» o «doble de lo recomendado».'
    q=None
    if re.search(r'doble de (?:la )?ultima cantidad',t):
        if ultimo is None: return 'Primero simula una cantidad de producción.'
        q=str(Decimal(str(ultimo))*2)
    elif doble or re.search(r'doble de lo recomendado',t):
        q=str(Decimal(str(need))*2)
    else:
        m=re.fullmatch(r'(?:que pasa )?(?:y )?si (?:preparo|produzco|compro|repongo|fabrico)\s+([+-]?\d+(?:[.,]\d+)?)(?:\s+(.+))?',t)
        if m:
            sufijo=(m[2] or '').strip()
            nombre=normalizar_texto(prod)
            permitidos={nombre,nombre+'s','',normalizar_texto(u),normalizar_texto(measure)}
            if sufijo in permitidos: q=m[1]
        elif ultimo is not None:
            m=re.fullmatch(r'(?:y )?si ([+-]?\d+(?:[.,]\d+)?)',t)
            if m: q=m[1]
    dinero=bool(re.search(r'cuant[oa]s?.*(?:dinero|perder|arriesg|riesgo)|(?:costo|dinero) en riesgo',t))
    sobra=bool(re.search(r'cuant[oa]s?.*sobr',t))
    falta=bool(re.search(r'cuant[oa]s?.*falt',t))
    if q is None and not (dinero or sobra or falta): return None
    if q is None:
        if ultimo is None: return 'Primero indica una cantidad para simular, por ejemplo: ¿Qué pasa si preparo 350?'
        q=ultimo
    number(str(q))
    e=simular_escenario(total,str(q),cost,stock,u)
    session['ultimo_escenario']=str(q)
    encabezado=f"Al {action} {cantidad(e['produccion'])}, "
    if dinero: return encabezado+f"el costo estimado en riesgo es ${e['costo_riesgo']:.2f}. No es una pérdida garantizada."
    if sobra: return encabezado+f"podrían sobrar {cantidad(e['excedentes'])}."
    if falta: return encabezado+f"podrían faltar {cantidad(e['faltantes'])}."
    return encabezado+f"podrían sobrar {cantidad(e['excedentes'])} y faltar {cantidad(e['faltantes'])}. Costo estimado en riesgo: ${e['costo_riesgo']:.2f}. Se recomienda {action} {cantidad(need)}."


def usd(x):
    return f"${x.quantize(Decimal('0.01'), rounding=ROUND_HALF_UP):.2f}"

def evaluar(p, descuento=0):
    # El precio cobrado se redondea a centavos antes de comparar con el costo.
    neto=(p*(100-Decimal(str(descuento)))/100).quantize(Decimal('.01'), rounding=ROUND_HALF_UP)
    margen=neto-unit_cost
    tasa=f"{100*margen/neto:.2f} %" if neto else 'Sin ventas cobradas'
    return neto,margen,tasa

def aviso(m):
    if m<0:
        return 'El precio queda por debajo del costo. Revisa la oferta antes de aplicarla.'
    if m==0:
        return 'Solo cubres el costo indicado. No queda margen para otros gastos.'
    return 'Queda margen bruto. Comprueba los demás gastos antes de aplicar la oferta.'

def error_mae(valor):
    return f'{valor:.6f}'.replace('.', ',')

def explicar_metodo(texto):
    tema=re.search(r'\b(?:prophet|profeta|metodos?|modelos?|mae|referencia semanal|error absoluto medio)\b',texto)
    motivo=re.search(r'por ?que|como|elig|escog|seleccion|compar|empata|igual|mejor|diferencia|menor error',texto)
    if not tema or not (motivo or 'mae' in texto or 'error absoluto medio' in texto):
        return None
    if re.search(r'ollama|qwen|modelo de lenguaje|modelo de (?:ia|inteligencia artificial)',texto):
        return None
    elegido=r['metodo']
    errores=r['errores']
    detalle=' · '.join(f'{methods[n]} {error_mae(e)}' for n,e in errores.items())
    fechas=pd.to_datetime(sales.loc[sales.article==prod,'date']).dt.normalize()
    completa=pd.date_range(end=fechas.max(),periods=7).isin(fechas).all()
    disponibles=[n for n in errores if n!='Semanal' or completa]
    empate=sum(errores[n]==errores[elegido] for n in disponibles)>1
    razon=('empató en el menor error con otro método disponible y se eligió el primero en el orden de evaluación'
           if empate else 'obtuvo el menor error entre los métodos disponibles')
    nota='' if completa else ' La referencia semanal quedó fuera de la selección porque faltan fechas en la última semana.'
    if not empate and any(abs(errores[n]-errores[elegido])<0.0005 for n in disponibles if n!=elegido):
        nota+=' La diferencia es muy pequeña. La selección usa los valores sin redondear.'
    return (f'Para {prod.title()} elegí {methods[elegido]} porque {razon}. '
            f'Comparé el error absoluto medio (MAE) en {r["dias_evaluados"]} días históricos, en {u}/día. '
            f'{detalle}.{nota} El error histórico no garantiza la precisión futura.')

def respuesta_comercial(pregunta):
    t=normalizar_texto(re.sub(r'^\s*\d+[.)]\s+', '', pregunta))
    comercial=re.search(r'promocion|oferta comercial|descuento|rebaja|atraer (?:nuevos )?clientes|gratis|\d+\s*(?:x|por)\s*\d+|paga \d|regalo',t)
    estrategia=re.search(r'mejorar mi (?:cafeteria|negocio|supermercado|tienda|panaderia|restaurante)|aumentar (?:las |mis )?ventas|fidelizar',t)
    consulta=re.search(r'margen|gananci|rentab|precio de venta|utilidad(?:es)?|ingresos|beneficio bruto|\b(?:gano|ganare|ganaria|ganariamos|ganamos|ganar|ganarias|facturaria|ingresaria|recaudaria)\b',t)
    if not (comercial or estrategia or consulta):
        return None
    if estrategia and not comercial and not consulta:
        pico=counts.loc[counts.demanda.idxmax()]
        return (f"Para {prod.title()}, prueba reservas para el {pico['dia'].lower()} "
                f"({pico['fecha']}), cuando se prevén {fmt(pico['demanda'])} {u}. "
                "Cuenta las reservas dentro del plan para no duplicar la preparación. "
                "Compara las ventas y sobrantes de ese día con los de la semana anterior.")
    if price is None:
        return ("Falta el precio de venta. Escríbelo en la barra lateral y pulsa «Analizar semana». "
                "Mientras tanto, prueba reservas anticipadas o destaca el producto del día sin reducir su precio.")
    if re.search(r'\b(?:presupuesto|demanda|inventario)\b',t) and re.search(r'\d',t):
        return 'Evalúa el cambio de demanda, presupuesto o inventario por separado del margen y los descuentos.'
    if comercial:
        combo=re.search(r'\b(\d+)\s*(?:x|por)\s*(\d+)\b',t)
        if combo and not re.search(r'%|gratis|por ciento|\$',t):
            cantidad,pagadas=map(int,combo.groups())
            if not 0<pagadas<cantidad<=100 or u!='unidades':
                return 'Usa una promoción de piezas enteras, por ejemplo 3x2 para entregar tres y cobrar dos.'
            ingreso=price*pagadas
            gasto=unit_cost*cantidad
            return (f"Al entregar {cantidad} y cobrar {pagadas}, ingresan {usd(ingreso)} "
                    f"y el costo es {usd(gasto)}. Margen bruto por paquete de {usd(ingreso-gasto)}. "
                    + aviso(ingreso-gasto))
        valores=re.findall(r'[+-]?\s*\d+(?:[.,]\d+)?',t)
        pct=re.search(r'([+-]?\s*\d+(?:[.,]\d+)?)\s*(?:%|por ciento)',t)
        if valores and (len(valores)!=1 or not pct or 'gratis' in t or '$' in t):
            return 'Indica un solo descuento en porcentaje o una oferta de piezas como 3x2.'
        if pct:
            d=Decimal(pct[1].replace(' ','').replace(',','.'))
            if not 0<=d<=100:
                return 'Usa un descuento entre 0 y 100 %.'
            neto,m,tasa=evaluar(price,d)
            return (f"Con {d} % de descuento, cobrarías {usd(neto)} por {measure}. "
                    f"Margen bruto de {usd(m)} por {measure} ({tasa}). "+aviso(m))
        ideas=("Destaca el producto del día con una foto en redes y abre reservas "
               "para retirar en el local. Mide cuántos clientes nuevos regresan. ")
        if price<=unit_cost:
            return ideas+aviso(price-unit_cost)+' Evita descuentos adicionales.'
        return ideas+f"Tu margen bruto habitual es {usd(price-unit_cost)} por {measure}. Prueba un porcentaje en Precio y margen antes de ofrecer un descuento."
    if re.search(r'\b(?:net[ao]s?|liquid[ao]s?)\b',t):
        return 'Para calcular la ganancia neta faltan los demás gastos. El panel estima el margen bruto.'
    if re.search(r'\d',t):
        return 'Para cambiar el precio, edita la barra lateral. Para evaluar un descuento pregunta, por ejemplo, «¿Qué margen deja un descuento del 10 %?»'
    return (f"Precio {usd(price)} y costo {usd(unit_cost)} por {measure}. "
            f"Margen bruto de {usd(base_margin)} por {measure} ({base_rate}). "
            f"Vendiendo {fmt(total)} {u} al precio indicado, el ingreso sería {usd(ingreso_total)} "
            f"y el costo sería {usd(costo_total)}. El margen bruto total sería {usd(margen_total)}, antes de otros gastos.")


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
    ilustrar('''<div class="zbrand"><svg aria-hidden="true" width="41" height="41" viewBox="0 0 44 44"><rect width="44" height="44" rx="14" fill="#006e50"/><path fill="#c8f577" d="M11 31Q4 14 34 9Q36 35 14 33L28 16Z"/><path fill="#eaffd8" d="M8 8Q22 8 19 15L13 12 17 17Q7 19 8 8"/></svg><span>Zero Waste <b>IA</b></span></div>''')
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
    measure='unidad' if u=='unidades' else u
    venta=st.text_input('Precio de venta por '+measure+' (USD, opcional)','',placeholder='Ej. 1,50',key='venta'+key,on_change=reset)
    i=st.text_input('Inventario disponible ('+u+')','' if custom else stock0,key='i'+key,on_change=reset)
    st.caption('Sin separadores de miles. Usa coma o punto decimal.')
    run=st.button('Analizar semana',type='primary',width='stretch')
    st.caption(f'{len(sales):,} registros · {len(names)} productos' if len(names)>1 else f'{len(sales)} registros · 1 producto')
    if not custom:
        st.caption('Datos simulados para demostración.')
        st.download_button('Descargar Excel de ejemplo',file.read_bytes(),file.name,width='stretch')

if S.pop('precio_ok',False) or run or ('first' not in S and not custom):
    S.first=True
    reset()
    try:
        cost,stock=number(c),number(i)
        if not re.fullmatch(r'\d+(?:[.,]\d{1,2})?',c.strip()):
            stop('Usa un costo en USD con hasta dos decimales.')
        if venta.strip() and (not re.fullmatch(r'\d+(?:[.,]\d{1,2})?',venta.strip()) or not 0<number(venta)<=1e10):
            stop('Usa un precio de venta positivo con hasta dos decimales o deja el campo vacío.')
    except ValueError:
        stop('Introduce costo e inventario no negativos, sin símbolos ni separadores de miles.')
    try:
        with st.spinner('Comparando los tres métodos de predicción…'):
            S.analysis=zw.iniciar(sales,units,prod,u,cost,stock,business,action,confirmar=confirmed)
        S.analysis['precio']=Decimal(venta.strip().replace(',','.')) if venta.strip() else None
        S.analysis['historial'][0]['content']+=f" Precio de venta en USD: {S.analysis['precio'] or 'desconocido'}. No inventes precios, costos ni descuentos. El inventario inicial no es un mínimo que debas conservar."
        S.dialog=[]
    except (ValueError,DecimalException,RuntimeError,OverflowError) as e:
        stop(str(e))
if 'analysis' not in S:
    ilustrar(f'<section class="zhero">{paisaje()}<div class="zcopy"><div class="zeyebrow">{icon("leaf")}{business}</div><div class="zname">{escape(prod.title())}</div><p>Planifica la semana y aprovecha tus existencias.</p></div></section>')
    st.info('Revisa los datos de la barra lateral y pulsa «Analizar semana».')
    st.stop()
session=S.analysis
r=session['resultado']
plan=session['plan']
stock=session['inventario']
cost=session['costo']
total=r['total']
price=session.get('precio')
unit_cost=Decimal(str(cost))
volume=Decimal(str(total))
informe=session['informe']
if price is not None:
    _,base_margin,base_rate=evaluar(price)
    ingreso_total=price*volume
    costo_total=unit_cost*volume
    margen_total=ingreso_total-costo_total
    informe+=f"\nPrecio por {measure} {usd(price)} · Costo {usd(unit_cost)}\nMargen bruto por {measure} {usd(base_margin)} ({base_rate})\nMargen si se vende toda la demanda prevista {usd(margen_total)} antes de otros gastos."
need=plan['total_produccion']
counts=pd.DataFrame(plan['plan'])
dates=counts.fecha
period=f'{dates.iloc[0]} — {dates.iloc[-1]}'
label=action.capitalize()
risk=simular_escenario(total,0,cost,stock,u)
headline=f'Se recomienda {action} {fmt(need)} {u} durante el periodo.' if need else f'El inventario cubre la demanda prevista. Excedente estimado de {fmt(risk["excedentes"])} {u}.'
ilustrar(f'<div class="zhead">Planificación semanal<span class="zdate">{icon("calendar")}{period}</span></div>')
ilustrar(f'<section class="zhero">{paisaje()}<div class="zcopy"><div class="zeyebrow">{icon("leaf")}{business}</div><div class="zname">{escape(prod.title())}</div><p>{escape(headline)}</p></div></section>')
def metrics(items):
    for col,(name,v) in zip(st.columns(len(items)),items):
        col.metric(name,v)
tarjetas=[('chart','Demanda semanal',fmt(total),u,'#def5e9','#007553'),
          ('box','Inventario inicial',fmt(stock),u,'#e4efff','#316dc9'),
          ('check','Por '+action,fmt(need),u,'#f0e8ff','#8550c7'),
          ('money','Costo en riesgo',f'${risk["costo_riesgo"]:.2f}','','#ffedd8','#bc6711')]
ilustrar('<div class="zcards">'+''.join(f'<div class="zcard"><div class="zlabel"><i style="--tint:{bg};--ink:{ink}">{icon(ic)}</i>{name}</div><div class="znum">{v} <small>{unit}</small></div></div>' for ic,name,v,unit,bg,ink in tarjetas)+'</div>')
overview,day,sim,ofertas,chat=st.tabs(['Resumen','Plan diario','Simulador','Precio y margen','Asistente IA'])
with overview:
    maximo=float(counts.demanda.max())
    tope=maximo or 1
    usado=min(stock,total)
    cobertura=100*float(usado)/float(total) if total else 0
    porcentaje=f'{cobertura:.1f}'.replace('.',',').removesuffix(',0')+' %' if total else '—'
    def compacto(x):
        if x>=1000000: return f'{x/1000000:.1f}'.replace('.',',')+' M'
        if x>=10000: return f'{x/1000:.1f}'.replace('.',',')+' k'
        return fmt(x)
    def barra(f):
        h=100*float(f.demanda)/tope
        peak=' zpeak' if f.demanda==maximo and maximo else ''
        hint=f'{f.dia} · {f.fecha}<br>Demanda · {fmt(f.demanda)} {u}<br>{label} · {fmt(f.produccion)} {u}'
        return f'<div class="zcolumn" tabindex="0"><div class="zbar{peak}" style="height:{h:.3f}%"><b>{compacto(f.demanda)}</b></div><small>{f.dia[:3]}</small><div class="zhint">{hint}</div></div>'
    grilla=''.join(f'<div class="zgrid" style="bottom:{i*25}%"><span>{compacto(tope*i/4)}</span></div>' for i in range(5))
    barras=''.join(barra(f) for f in counts.itertuples())
    st.html(f"""<div class="zsplit">
    <section class="zpanel"><div class="zline"><div class="ztitle">Demanda diaria</div><span class="zpill">Máximo · {fmt(maximo)} {u}</span></div>
    <div class="zsub">Pronóstico de 7 días tras la última venta · {u}</div>
    <div class="zplot">{grilla}{barras}</div></section>
    <section class="zpanel"><div class="ztitle">Cobertura del inventario</div>
    <div class="zsub">Demanda cubierta con tus existencias</div>
    <div class="zring" style="--part:{cobertura:.4f}%"><b>{porcentaje}</b></div>
    <div class="zlegend"><span>Del inventario</span><b>{fmt(usado)} {u}</b></div>
    <div class="zlegend"><span>Por {action}</span><b>{fmt(need)} {u}</b></div></section></div>""")
    methods={'Original':'Prophet original','Ajustado':'Prophet ajustado','Semanal':'Referencia semanal'}
    filas=''.join(f'<div class="zrow {"zselected" if name==r["metodo"] else ""}"><span>{methods[name]}{" · Elegido" if name==r["metodo"] else ""}</span><b>{error_mae(error)}</b></div>' for name,error in r['errores'].items())
    st.html(f'<section class="zpanel"><div class="ztitle">Comparación de métodos</div><div class="zsub">Error absoluto medio en {r["dias_evaluados"]} días históricos ({u}/día)</div>{filas}<div class="zsub">Se elige el menor error disponible. Un error histórico bajo no garantiza ventas futuras.</div></section>')
    st.caption('El cálculo supone que las existencias siguen vigentes. El costo en riesgo solo considera el excedente del inventario inicial.')

# Componentes visuales de las cuatro herramientas.
st.html("""<style>
.ztool{position:relative;overflow:hidden;isolation:isolate;display:flex;align-items:center;justify-content:space-between;gap:12px;border-radius:19px;min-height:115px;padding:15px 24px;background:linear-gradient(105deg,var(--paper),var(--wash))}
.ztool:before,.ztool:after{content:"";position:absolute;z-index:-1;right:-14px;width:205px;height:205px;border-radius:50%;border:1px solid #fff9}
.ztool:after{right:12px;width:150px;height:150px;background:#ffffff52}
.ztool img{width:154px;height:104px;flex-shrink:0;animation:zbob 5s infinite ease-in-out}
.ztool .zkicker,.zeyetext{font-size:11px;font-weight:730;text-transform:uppercase;letter-spacing:1.5px;color:var(--accent,#087057);overflow-wrap:anywhere}
.ztool .zt{font-size:clamp(22px,2.1vw,31px);font-weight:750;letter-spacing:-.8px;line-height:1.18;color:#103d34;margin:5px 0}
.ztool .zd{font-size:15px;color:#34594f;line-height:1.4}
.ztool>div{min-width:0;overflow-wrap:anywhere}
@keyframes zbob{50%{transform:translateY(-3px) rotate(2deg)}}
.st-key-scenario,.st-key-discountbox,.st-key-chatbox,.st-key-exports,.st-key-noprice{padding:21px 23px;background:white;border:1px solid #dce9e2;border-radius:19px;box-shadow:0 4px 15px #29473504}
.st-key-scenario button,.st-key-discountbox button,.st-key-chatbox button[kind=secondary],.st-key-exports button,.st-key-noprice button{border:1px solid #dbe8e1;background:#f7faf8;color:#155340;border-radius:12px;transition:.2s}
.st-key-scenario button:hover,.st-key-discountbox button:hover,.st-key-chatbox button[kind=secondary]:hover,.st-key-exports button:hover{background:#e3f6e9;border-color:#87c8ac;transform:translateY(-1px)}
.st-key-scenario button p,.st-key-chatbox button p,.st-key-discountbox button p{font-size:14px}
.st-key-scenario [data-baseweb=input],.st-key-noprice [data-baseweb=input]{background:#f4f8f5}
.zlist{background:white;border-radius:18px;border:1px solid #dfe9e3;overflow:hidden;font-variant-numeric:tabular-nums}
.zday{display:grid;grid-template-columns:1.15fr 1.9fr 1fr 1fr 1fr 1fr;gap:10px;align-items:center;text-align:right;padding:12px 21px;border-bottom:1px solid #edf2ef;font-size:15px}
.zday>div{min-width:0;overflow-wrap:anywhere}
.zday>div:first-child{text-align:left}
.zday small{color:#61776d;font-size:12px;display:block}
.zday:not(.zth):hover{background:#f6fcf8}
.zday .zqty{font-weight:700;color:#00684e;display:inline-block;background:#e1f6ea;padding:3px 10px;border-radius:9px}
.zth,.zfoot{font-size:13px;font-weight:650;color:#46645b;background:#f0f6f2}
.zfoot{font-size:15px;background:#e6f5ee;color:#124f3e}
.zmeter{display:flex;height:11px;background:#eef3f1;overflow:hidden;border-radius:14px;flex:1}
.zmeter i{display:block;animation:zgrow .65s ease-out both;transform-origin:left}
@keyframes zgrow{from{transform:scaleX(0)}to{transform:scaleX(1)}}
.zkeys,.zflex{display:flex;align-items:center;flex-wrap:wrap;gap:10px 18px}
.zkeys{color:#456659;font-size:14px}
.zkeys i{display:inline-block;width:11px;height:11px;border-radius:4px;margin-right:5px}
.zcompare{margin:18px 0 0}
.zcompare .zline{font-size:14px;margin-bottom:6px}
.zcompare .zmeter{height:15px}
.zbadge{font-size:13px;font-weight:650;padding:5px 10px;border-radius:30px;display:inline-block;background:#e2f6eb;color:#09694d}
.zbadge.warn{background:#fff0d9;color:#935304}
.zbadge.loss{background:#ffebe9;color:#a93632}
.zresult{border-radius:18px;padding:21px 22px;background:#103f36;color:#effff5;position:relative;overflow:hidden;isolation:isolate}
.zresult:after{content:"";width:160px;height:160px;border-radius:50%;position:absolute;right:-46px;top:-59px;z-index:-1;box-shadow:0 0 0 18px #ffffff08,0 0 0 37px #ffffff08;background:#c2ef7c15}
.zresult .zeyetext{color:#c0ef9d}
.zbig{font-size:clamp(26px,2.35vw,36px);font-weight:720;letter-spacing:-.8px;line-height:1.25;overflow-wrap:anywhere;margin:6px 0}
.zresult .zsub{color:#d5e9de}
.zresult .zline{font-size:14px;border-top:1px solid #ffffff29;margin-top:12px;padding-top:10px}
.zresult .zline b{color:#fff}
.zresult.znegative{background:#76332e}.znegative .zeyetext,.znegative .zsub{color:#ffe2d5}
.zsmalltext{font-size:14px;color:#547066;margin-top:10px;line-height:1.44}
.zhintbox{border-radius:14px;background:#eff8f2;padding:13px 16px;color:#285745;font-size:15px;line-height:1.5;margin-top:15px}
.zhintbox.warm{background:#fff6e6;color:#79470f}
.zhintbox.neg{background:#fff0ee;color:#982a29}
.st-key-discountbox [data-testid=stMetric],.st-key-scenario [data-testid=stMetric]{padding:12px 14px;background:#f6f9f7;border:0;border-radius:13px}
.st-key-discountbox [data-testid=stMetricValue],.st-key-scenario [data-testid=stMetricValue]{font-size:clamp(18px,1.65vw,26px)}
.zdialog{display:flex;gap:9px;margin:5px 0;align-items:flex-start}
.zdialog.zmine{justify-content:flex-end}
.zbubble{font-size:15px;line-height:1.5;white-space:pre-wrap;overflow-wrap:anywhere;padding:12px 16px;border-radius:4px 17px 17px;background:#eff6f1;color:#174436;max-width:86%;animation:zwIn .22s both}
.zmine .zbubble{background:#076850;color:white;border-radius:17px 4px 17px 17px}
.zavatar{flex-shrink:0;border-radius:12px;background:#d8f4e2;color:#066449;font-weight:740;display:grid;place-items:center;width:34px;height:34px;font-size:13px}
.zmine .zavatar{background:#eee9ff;color:#5a3fa6}
.zchatplan{margin:7px 0;max-width:440px}.zchatplan .zline{font-size:14px;border-bottom:1px solid #d9e7dc;padding:4px 0}.zbotlabel{color:#087453;font-size:12px;font-weight:720;margin-bottom:3px}
.st-key-chatbox [data-testid=stChatInput]{border:1px solid #bddacd;border-radius:16px;background:#f7faf8}
.st-key-chatbox [data-testid=stChatInput]:focus-within{border-color:#008463;box-shadow:0 0 0 3px #21a87814}
.zmobile{display:none}
@media(max-width:1050px){.zday{padding:11px 12px;grid-template-columns:1.1fr 1fr 1fr 1fr 1fr 1fr}.ztool img{width:118px}.ztool{padding:16px 19px}.zpanel{padding:17px}.zday .zqty{padding:3px 5px}}
@media(max-width:760px){.ztool{padding:16px;min-height:108px}.ztool img{width:74px;height:80px}.ztool:before,.ztool:after{display:none}.ztool .zd{font-size:13px}
.zday{grid-template-columns:repeat(4,1fr);gap:8px 5px;text-align:left;font-size:14px}.zday>div:first-child{grid-column:1/3}.zday>div:nth-child(2){grid-column:3/5}.zday small{display:inline;margin-left:4px}
.zmobile{display:block;color:#5c7669;font-weight:500;font-size:11px}.zth{display:none}.zfoot>div:nth-child(2){display:none}
.zday .zqty{padding:0;background:none}.zfoot>div:first-child{grid-column:1/-1}
.st-key-chatbox,.st-key-scenario,.st-key-exports,.st-key-discountbox,.st-key-noprice{padding:14px}
.zbubble{font-size:14px;padding:10px 12px}.zavatar{width:28px;height:28px}.zdialog{gap:5px}
.zresult{padding:17px}.ztool .zkicker{font-size:10px}}
@media(prefers-reduced-motion:reduce){.ztool img,.zmeter i,.zbubble{animation:none}}
</style>""")

def herramienta(tipo,titulo,descripcion):
    # Ilustraciones vectoriales originales del panel.
    dibujos={
        'plan':('Plan diario','#ecf4ff','#d1e6ff','#305cb4','''
        <g transform="rotate(-7 84 58)"><rect x="36" y="17" width="98" height="84" rx="14" fill="#3467b3"/>
        <rect x="34" y="12" width="98" height="83" rx="13" fill="#fff"/>
        <path d="M34 37V25Q34 12 47 12H119Q132 12 132 25V37Z" fill="#538ced"/>
        <path d="M57 7v15M109 7v15" stroke="#173e69" stroke-width="7" stroke-linecap="round"/>
        <path d="M51 52h8m14 0h8m14 0h8M51 68h8m14 0h8m14 0h8M51 83h8m14 0h8" stroke="#bfd9ff" stroke-width="8" stroke-linecap="round"/></g>
        <circle cx="124" cy="80" r="25" fill="#008265"/><path d="m112 80 8 8 16-17" stroke="white" fill="none" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'''),
        'sim':('Simulador','#f3efff','#e4dafc','#6744ac','''
        <path d="M82 50 58 30Q32 25 35 51Z" fill="#77be65"/><path d="M90 47Q90 6 129 9Q137 41 90 47" fill="#188367"/>
        <circle cx="47" cy="48" r="21" fill="#f3885c"/><circle cx="82" cy="40" r="23" fill="#ffbf52"/>
        <circle cx="117" cy="50" r="22" fill="#91d26f"/><path d="M83 21Q69 2 55 12Q61 28 83 21" fill="#157655"/>
        <path d="M19 49H148L137 99H30Z" fill="#6d4ca9"/><rect x="16" y="47" width="136" height="17" rx="5" fill="#a889eb"/>
        <rect x="23" y="71" width="123" height="21" rx="4" fill="#9472d5"/><rect x="63" y="74" width="42" height="12" rx="6" fill="#52378b"/>'''),
        'price':('Precio y margen','#fff6df','#ffe7b4','#8f5508','''
        <g transform="rotate(-26 82 55)"><path d="M29 30Q29 20 39 20H106L140 57 108 94H39Q29 94 29 84Z" fill="#e39416"/>
        <path d="M24 24Q24 14 34 14H102L136 51 104 88H34Q24 88 24 78Z" fill="#ffc44f"/>
        <path d="M47 71 89 31" stroke="#fff" stroke-width="7" stroke-linecap="round"/>
        <g fill="none" stroke="#fff" stroke-width="6"><circle cx="52" cy="37" r="7"/><circle cx="84" cy="66" r="7"/></g>
        <circle cx="113" cy="52" r="6" fill="#94622d"/><path d="M113 52Q162 64 156 40Q150 25 130 38" fill="none" stroke="#166555" stroke-width="4"/></g>'''),
        'chat':('Asistente IA','#e1f8ed','#c4f0d7','#08684e','''
        <path d="M82 41V20" stroke="#104937" stroke-width="5"/><path d="M82 27Q79 1 111 4Q110 28 82 27" fill="#3db376"/>
        <path d="M82 26Q53 29 53 9Q78 5 82 26" fill="#92d746"/>
        <rect x="19" y="51" width="127" height="27" rx="11" fill="#0a8b69"/><rect x="27" y="31" width="111" height="70" rx="31" fill="#77c7a1"/>
        <rect x="27" y="28" width="111" height="67" rx="29" fill="#fff"/><rect x="39" y="40" width="87" height="45" rx="21" fill="#124638"/>
        <path d="M60 55v9m45-9v9M75 68q8 9 16 0" fill="none" stroke="#bef992" stroke-width="5" stroke-linecap="round"/>''')}
    nombre,fondo,final,color,arte=dibujos[tipo]
    ilustrar(f"""<section class="ztool" style="--paper:{fondo};--wash:{final};--accent:{color}">
    <div><div class="zkicker">{nombre} · {escape(prod.title())}</div><div class="zt">{escape(titulo)}</div><div class="zd">{escape(descripcion)}</div></div>
    <svg aria-hidden="true" viewBox="0 0 168 114"><ellipse cx="83" cy="104" rx="59" ry="6" fill="{color}" opacity=".12"/>{arte}
    <path d="m14 12 3 8 8 3-8 3-3 8-3-8-8-3 8-3ZM150 74l2 6 6 2-6 2-2 6-2-6-6-2 6-2Z" fill="white"/></svg></section>""")

def linea(nombre,valor):
    return f'<div class="zline"><span>{escape(nombre)}</span><b>{escape(valor)}</b></div>'

def medidor(tramos):
    return '<div class="zmeter" aria-hidden="true">'+''.join(
        f'<i style="width:{max(0,min(100,pct)):.6f}%;background:{color}"></i>'
        for pct,color in tramos)+'</div>'

def comparar(nombre,valor,pct,color):
    return '<div class="zcompare">'+linea(nombre,valor)+medidor([(pct,color)])+'</div>'

def fijar(campo,valor):
    S[campo]=valor

def cantidad(n):
    return f'{fmt(n)} {u}'

with day:
    herramienta('plan',f'{cantidad(need)} por {action}',f'Del {dates.iloc[0]} al {dates.iloc[-1]} · Usa primero las existencias vigentes.')
    daily=counts.rename(columns=dict(dia='Día',fecha='Fecha',demanda='Demanda',inventario_utilizado='Stock usado',produccion=label,inventario_restante='Stock restante'))
    def fila_plan(nombre,fecha,d,uso,n,saldo,fin=False):
        barras=medidor([(100*uso/tope,'#5994de'),(100*n/tope,'#069575')]) if not fin else ''
        def celda(t,v,realce=False):
            texto=fmt(v)
            if realce:
                texto=f'<span class="zqty">{texto}</span>'
            return f'<div><span class="zmobile">{t}</span>{texto}</div>'
        return (f'<div class="zday {"zfoot" if fin else ""}"><div><b>{nombre}</b><small>{fecha}</small></div>'
                f'<div>{barras}</div>'+celda('Demanda',d)+celda('Stock usado',uso)+celda(label,n,True)+celda('Restante',saldo)+'</div>')
    filas_plan=''.join(fila_plan(f.dia,f.fecha,f.demanda,f.inventario_utilizado,f.produccion,f.inventario_restante) for f in counts.itertuples())
    total_plan=fila_plan('Total',u,total,usado,need,plan['inventario_restante'],True)
    st.html(f"""<div class="zline"><div class="ztitle">Distribución semanal</div><div class="zkeys"><span><i style="background:#5994de"></i>Inventario usado</span><span><i style="background:#069575"></i>Por {action}</span></div></div>""")
    st.html(f"""<section class="zlist"><div class="zday zth"><div>Día</div><div>Distribución</div><div>Demanda</div><div>Stock usado</div><div>{label}</div><div>Restante</div></div>{filas_plan}{total_plan}</section>""")
    st.caption(f'Cantidades en {u}. La barra más larga representa la demanda máxima. El stock restante es el inventario previsto al cierre de cada día. Verifica la caducidad y los tiempos de entrega.')
    with st.container(horizontal=True):
        st.download_button('Descargar plan CSV',daily.assign(Medida=u).to_csv(index=False,sep=';',decimal=',').encode('utf-8-sig'),'plan_semanal.csv',icon=':material/table_view:')
        st.download_button('Descargar informe TXT',informe.encode('utf-8-sig'),'informe.txt',icon=':material/download:')

with sim:
    herramienta('sim','Prueba otra cantidad',f'El plan recomienda {action} {cantidad(need)}. Los cambios aquí no modifican tu inventario.')
    qid='q'+key+c+'|'+i
    control,resultado=st.columns([1,1.14])
    with control.container(key='scenario'):
        st.html('<div class="ztitle">Tu escenario</div>')
        q=st.text_input(f'Cantidad adicional por {action} ({u})',fmt(need),key=qid)
        with st.container(horizontal=True,gap='small'):
            for titulo,factor in [('−20 %',.8),('Plan',1),('+20 %',1.2)]:
                ajuste=Decimal(str(need))*Decimal(str(factor))
                valor=ajuste.quantize(Decimal('1' if u=='unidades' else '.001'),rounding=ROUND_HALF_UP)
                if 0<=valor<=10**10:
                    st.button(titulo,key='sim'+titulo,on_click=fijar,args=(qid,fmt(valor)),disabled=not need and factor!=1)
        st.caption('Los porcentajes se aplican a la cantidad recomendada. «Plan» restaura el valor inicial.')
        st.html(linea('Inventario inicial',cantidad(stock))+linea('Demanda prevista',cantidad(total)))
    try:
        number(q)
        trial=simular_escenario(total,q,cost,stock,u)
        disponible=trial['disponibles']
        sobra,falta=trial['excedentes'],trial['faltantes']
        techo=max(disponible,total,1e-10)
        if sobra:
            estado,tono='Excedente estimado','warn'
            mensaje=f'Podrían sobrar {cantidad(sobra)}. '
            mensaje+=f'Puedes reducir el lote en {cantidad(min(trial["produccion"],sobra))}.' if stock<=total else 'El inventario inicial ya supera la demanda. Revisa los lotes disponibles.'
        elif falta:
            estado,tono='Demanda sin cubrir','warn'
            mensaje=f'Faltarían {cantidad(falta)}. Suma esa cantidad al lote para cubrir la demanda prevista.'
        else:
            estado,tono='En equilibrio',''
            mensaje='Cubres exactamente la demanda prevista con el inventario y la cantidad adicional.'
        with resultado:
            st.html(f"""<section class="zpanel"><div class="zline"><div class="ztitle">Resultado</div><span class="zbadge {tono}">{estado}</span></div>
            {comparar('Demanda prevista',cantidad(total),100*total/techo,'#91b8e9')}
            {comparar('Total disponible',cantidad(disponible),100*disponible/techo,'#e79a32' if sobra else '#079575')}
            <div class="zhintbox {'warm' if tono else ''}">{mensaje}</div></section>""")
        metrics([('Disponible',cantidad(disponible)),('Sobrarían',cantidad(sobra)),('Faltarían',cantidad(falta)),('Costo en riesgo',f'${trial["costo_riesgo"]:.2f}')])
        st.caption('El costo en riesgo es el costo del excedente. La pérdida real depende de cuánto puedas vender o recuperar.')
    except (ValueError,DecimalException) as e:
        resultado.error('Usa una cantidad no negativa. Ingresa piezas enteras o hasta tres decimales para kg y litros.')

with ofertas:
    herramienta('price','Precio y margen bruto',f'Compara tu precio habitual con una oferta. El costo indicado es {usd(unit_cost)} por {measure}.')
    if price is None:
        with st.container(key='noprice'):
            st.html('<div class="ztitle">Calcula tu margen</div><div class="zsub">Introduce el precio habitual para ver cuánto queda después de cubrir el costo y probar descuentos.</div>')
            def guardar_precio():
                v=S['nuevo_precio'+key].strip().replace(',','.')
                if re.fullmatch(r'\d+(?:\.\d{1,2})?',v) and 0<Decimal(v)<=10**10:
                    S['venta'+key]=v.replace('.',',')
                    S['precio_ok']=True
                else:
                    S['precio_error']=True
            st.text_input('Precio por '+measure+' en USD',key='nuevo_precio'+key,placeholder='Ej. 2,00')
            st.button('Calcular margen',on_click=guardar_precio,icon=':material/calculate:')
            if S.pop('precio_error',False):
                st.error('Escribe un precio positivo con hasta dos decimales.')
    else:
        leftp,rightp=st.columns([1,1.2])
        with leftp:
            st.html(f"""<section class="zresult {'znegative' if base_margin<0 else ''}">
            <div class="zeyetext">Margen semanal estimado</div>
            <div class="zbig">{usd(margen_total)}</div><div class="zsub">Si vendes {cantidad(total)} al precio habitual</div>
            {linea('Ingresos',usd(ingreso_total))}{linea('Costo de lo vendido',usd(costo_total))}
            {linea('Margen sobre ventas',base_rate)}</section>""")
            st.html(f"""<section class="zpanel"><div class="ztitle">Precio habitual</div>
            {comparar('Precio por '+measure,usd(price),100*float(price/max(price,unit_cost)),'#149472')}
            {comparar('Costo por '+measure,usd(unit_cost),100*float(unit_cost/max(price,unit_cost)),'#e8a241')}
            <div class="zhintbox {'neg' if base_margin<0 else ''}">Margen por {measure} <b>{usd(base_margin)}</b></div></section>""")
            if base_margin<=0:
                st.warning(aviso(base_margin))
        with rightp.container(key='discountbox'):
            st.html('<div class="ztitle">Simular un descuento</div>')
            did='descuento'+key+str(price)
            discount=st.slider('Descuento (%)',0,100,10,key=did)
            with st.container(horizontal=True,gap='small'):
                for pct in [0,10,25,50]:
                    st.button(f'{pct} %',key='pct'+str(pct),on_click=fijar,args=(did,pct))
            neto,m,tasa=evaluar(price,discount)
            metrics([('Precio con descuento',usd(neto)),('Margen por '+measure,usd(m))])
            st.html(linea('Margen sobre ventas',tasa)+linea('Margen semanal con oferta',usd(m*volume)))
            (st.warning if m<=0 else st.success)(aviso(m))
            st.caption('Se aplica el descuento a toda la demanda estimada, sin suponer que aumenten las ventas.')
        st.caption('El costo incluye el inventario inicial vendido al mismo costo por medida. El margen bruto excluye los demás gastos del negocio.')

with chat:
    herramienta('chat','¿Qué quieres revisar?',f'Consulta la demanda, el inventario y los costos de tu semana.')
    def limpiar_chat():
        S.dialog=[]
        session['historial']=session['historial'][:1]
        session.pop('ultimo_escenario',None)
    def mensaje(role,texto):
        yo=role=='user'
        avatar='<div class="zavatar">Tú</div>' if yo else '<div class="zavatar">'+icon('leaf')+'</div>'
        nombre='' if yo else '<div class="zbotlabel">Zero Waste IA</div>'
        contenido=escape(str(texto))
        if not yo and str(texto).startswith('PLAN DIARIO DE '):
            filas_chat=''.join(f'<div class="zline"><span>{f.dia} · {f.fecha[:5]}</span><b>{cantidad(f.produccion)}</b></div>' for f in counts.itertuples())
            contenido=(f'<b>{label} esta semana · {cantidad(need)}</b>'
                       f'<div class="zsub">Inventario inicial · {cantidad(stock)}</div>'
                       f'<div class="zchatplan">{filas_chat}</div>'
                       f'<div class="zsub">Inventario restante · {cantidad(plan["inventario_restante"])}</div>'
                       '<div class="zsub">El plan supone que el inventario sigue vigente. Consulta el desglose en Plan diario.</div>')
        burbuja=f'<div class="zbubble">{nombre}{contenido}</div>' 
        ilustrar(f'<div class="zdialog {"zmine" if yo else ""}">'+(burbuja+avatar if yo else avatar+burbuja)+'</div>')

    with st.container(key='chatbox',gap='small'):
        with st.container(horizontal=True,gap='small',vertical_alignment='center'):
            st.html('<div class="zeyetext">Consultas rápidas</div>')
            st.button('Limpiar chat',icon=':material/delete_outline:',on_click=limpiar_chat,key='limpiar',type='tertiary')
        preguntas=[
            ('Plan diario','calendar_month','¿Cómo distribuirías mi plan semanal?'),
            ('Demanda +20 %','trending_up','¿Qué pasa si aumenta la demanda un 20 %?'),
            ('Reducir desperdicio','eco',f'¿Cómo puedo reducir el desperdicio de {prod.lower()}?'),
            ('Método elegido','insights','¿Por qué elegiste ese método?')]
        sugerencia=None
        with st.container(horizontal=True,gap='small'):
            for texto,simbolo,pregunta in preguntas:
                if st.button(texto,icon=f':material/{simbolo}:',key='ask'+simbolo):
                    sugerencia=pregunta
        historial=st.container(key='mensajes',gap=None,border=False,
                               height=360 if len(S.dialog)>=2 else 'content',autoscroll=True)
        with historial:
            if not S.dialog and not sugerencia:
                mensaje('assistant',f'Para cubrir la demanda prevista de {cantidad(total)}, el plan recomienda {action} {cantidad(need)}. ¿Quieres probar otra cantidad?')
            for role,msg in S.dialog:
                mensaje(role,msg)
        entrada=st.chat_input(f'Pregunta sobre {prod.lower()}…',max_chars=600)
        prompt=entrada or sugerencia
        if prompt and prompt.strip():
            with historial:
                mensaje('user',prompt)
                with st.spinner('Consultando…'):
                    try:
                        consulta=mejorar_consulta(prompt,session['historial'],prod)
                        answer=respuesta_contextual(consulta) or explicar_metodo(normalizar_texto(consulta)) or respuesta_comercial(consulta)
                        if answer is None:
                            answer=zw.preguntar(session,consulta)
                        else:
                            session['historial'].extend([dict(role='user',content=prompt),dict(role='assistant',content=answer)])
                    except (ValueError,OverflowError,DecimalException):
                        answer='Revisa la cantidad y la medida de tu consulta.'
                mensaje('assistant',answer)
                S.dialog.extend([('user',prompt),('assistant',answer)])
        st.caption('Python calcula los escenarios. Las preguntas abiertas requieren Ollama con Qwen en el equipo que ejecuta la web.')
