"""Ejecutar desde la carpeta del proyecto con python prueba_panel.py."""
from streamlit.testing.v1 import AppTest
from pathlib import Path
at=AppTest.from_file('app.py',default_timeout=90).run()
def verificar(total,plan):
    assert not at.exception and not at.error, (at.exception,at.error)
    s=at.session_state['analysis']
    print(s['resultado']['producto'],s['resultado']['total'],s['plan']['total_produccion'],flush=True)
    assert abs(s['resultado']['total']-total)<0.01
    assert abs(s['plan']['total_produccion']-plan)<0.01
verificar(168,148)
next(t for t in at.text_input if t.label.startswith('Cantidad adicional')).set_value('2,5').run()
assert at.error
next(t for t in at.text_input if t.label.startswith('Cantidad adicional')).set_value('200').run()
assert at.metric[-1].value=='$39.00'
at.chat_input[0].set_value('¿Qué pasa si preparo 200 muffins?').run()
assert '39.00' in at.session_state['dialog'][-1][1]
at.selectbox[1].select('LIMONADA').run()
assert 'analysis' not in at.session_state
at.button[0].click().run()
verificar(75.016,64.516)
assert not at.session_state['dialog']
at.selectbox[0].select('Supermercado · demo').run()
at.button[0].click().run()
verificar(620,519.5)
at.chat_input[0].set_value('ke pasa si konpro 700 kilos').run()
assert '225.63' in at.session_state['dialog'][-1][1]
at.selectbox[0].select('Subir CSV o Excel').run()
for filename in ['falta_medida.csv','mezcla_medidas.csv']:
    at.file_uploader[0].upload(filename,Path('datos',filename).read_bytes(),'text/csv').run()
    assert at.error and not at.exception
    print(at.error[0].value)
    at.file_uploader[0].clear().run()
print('Panel verificado')
