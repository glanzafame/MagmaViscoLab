"""Run after Streamlit is installed: python -m pytest -q tests/test_app.py."""
from pathlib import Path
import pytest
pytest.importorskip('streamlit')
from streamlit.testing.v1 import AppTest
APP=str(Path(__file__).resolve().parents[1]/'app.py')
PAGES=['Data','Calculator','2D Plot','3D Plot','Compare models','User Guide']

def goto(at,page):
    return at.button(key='nav_'+str(PAGES.index(page))).click().run()

def test_pages():
    at=AppTest.from_file(APP,default_timeout=60).run()
    assert not at.exception
    for page in PAGES+['Calculator']:
        goto(at,page); assert not at.exception,page

def test_calculate():
    at=AppTest.from_file(APP,default_timeout=60).run()
    at.number_input(key='global_crystal_Vona2011_rp').set_value(6.).run()
    at.button(key='calculate').click().run();assert not at.exception
    f=at.session_state['calc_result']['frame']; assert len(f)==6 and abs(f.loc[f.output=='log10_eta_mcb','value'].iloc[0]-1.8126646105287532)<1e-9
    at.button(key='calculate_all').click().run();assert not at.exception and len(at.session_state['calc_result']['frame'])==18

def test_plot_pages():
    at=AppTest.from_file(APP,default_timeout=60).run()
    for page,key in [('2D Plot','sweep2'),('3D Plot','sweep3'),('Compare models','compare')]:
        goto(at,page);at.button(key=key+'_run').click().run();assert not at.exception and not at.session_state[key+'_result']['frame'].empty

def test_overlay_visibility_preserves_snapshot():
    at=AppTest.from_file(APP,default_timeout=60).run()
    at.number_input(key='global_crystal_Vona2011_rp').set_value(6.).run()
    goto(at,'3D Plot')
    at.multiselect(key='sweep3_samples_0').set_value(['Basalt','Andesite','Rhyolite']).run()
    at.button(key='sweep3_run').click().run();assert not at.exception
    r=at.session_state['sweep3_result']; ident=r['id']; names=r['frame'].series.unique().tolist()
    assert names==['Basalt','Andesite','Rhyolite']
    key='sweep3_result_visible_'+ident
    assert at.multiselect(key=key).value==names
    at.multiselect(key=key).set_value(['Basalt','Rhyolite']).run();assert not at.exception
    at.slider(key='sweep3_result_opacity_'+ident+'_0').set_value(.5).run();assert not at.exception
    at.checkbox(key='sweep3_result_mesh').check().run();assert not at.exception
    assert at.session_state['sweep3_result']['id']==ident
    at.multiselect(key=key).set_value([]).run();assert not at.exception
    assert at.session_state['sweep3_result']['id']==ident

def test_guide_keeps_model_settings():
    at=AppTest.from_file(APP,default_timeout=60).run()
    at.number_input(key='global_crystal_Vona2011_rp').set_value(6.).run()
    at.selectbox(key='policy').set_value('strict').run()
    goto(at,'User Guide');assert not at.exception
    assert not any(w.key=='global_crystal_Vona2011_rp' for w in at.number_input)
    goto(at,'Calculator');assert not at.exception
    assert at.number_input(key='global_crystal_Vona2011_rp').value==6.
    assert at.selectbox(key='policy').value=='strict'
