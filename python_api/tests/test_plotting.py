"""Headless regression tests for the optional plotting layer."""
import json
import subprocess
import sys
from copy import deepcopy
from dataclasses import asdict
import numpy as np
import pandas as pd
import pytest
import magmaviscolab as m
import matplotlib
matplotlib.use('Agg',force=True)
import matplotlib.pyplot as plt

@pytest.fixture(autouse=True)
def close():
    yield
    plt.close('all')


def test_optional_import():
    code='''import sys
from importlib.abc import MetaPathFinder
class NoMatplotlib(MetaPathFinder):
    def find_spec(self,fullname,*args):
        if fullname.startswith('matplotlib'): raise ImportError('disabled')
sys.meta_path.insert(0,NoMatplotlib())
import magmaviscolab as m
assert m.melt(m.example()[0], model='Giordano2008').loc[0,'log10_eta_m'] > 0
try: m.plot2d(m.example(),x='Temperature',start=900,stop=1100,step=100,melt='Giordano2008')
except ImportError as e: assert 'pip install matplotlib' in str(e)
else: raise AssertionError('Expected missing Matplotlib error')
'''
    subprocess.run([sys.executable,'-c',code],check=True)


def test_multi_sample_2d():
    samples=m.example(); before=[asdict(s) for s in samples]
    r=m.plot2d(samples,x='Temperature',start=1000,stop=1200,step=50,melt='Giordano2008',show=False)
    assert len(r.data)==15 and len(r.ax.lines)==3
    for _,row in r.data.iterrows():
        s=deepcopy(next(s for s in samples if s.name==row.Sample)); s.temperature=row.x
        assert row.value==m.melt(s,model='Giordano2008').iloc[0].log10_eta_m
    assert [asdict(s) for s in samples]==before

@pytest.mark.parametrize('axis,values,output,opts,attr',[
    ('H2O',(1,2,.5),'log10_eta_m',{'melt':'Giordano2008'},'H2O'),
    ('Crystals',(10,20,5),'log10_eta_mc',{'melt':'Giordano2008','crystal':'Roscoe1952'},'crystals'),
    ('Vesicles',(5,15,5),'log10_eta_mb',{'melt':'Giordano2008','vesicle':'Mader2013'},'Vesicles'),
    ('Crystals',(10,20,5),'eta_r_c',{'crystal':'Roscoe1952'},'crystals'),
    ('Vesicles',(5,15,5),'eta_r_b',{'vesicle':'Mader2013'},'Vesicles'),
    ('Temperature',(1000,1100,50),'log10_eta_mcb',{'melt':'Giordano2008','crystal':'Roscoe1952','vesicle':'Mader2013'},'temperature'),
])
def test_all_outputs(axis,values,output,opts,attr):
    s=m.example()[0]; r=m.plot2d(s,x=axis,start=values[0],stop=values[1],step=values[2],output=output,show=False,**opts)
    for row in r.data.to_dict('records'):
        point=deepcopy(s); setattr(point,attr,row['x']); cfg={}
        for group in opts:
            cfg[group+'_model']=row[group+'_model']; cfg[group+'_parameters']=json.loads(row[group+'_parameters'])
        assert row['value']==m.Calculator().calculate(point,outputs=[output],**cfg)[output]

@pytest.mark.parametrize('model,key',[('Vona2011','gamma'),('Caricchi2007','strain_rate')])
def test_strain(model,key):
    s=m.example()[0]; spec=m.select(model,**({'rp':6} if model=='Vona2011' else {}))
    r=m.plot2d(s,x='strain_rate',start=.1,stop=.3,step=.1,crystal=spec,calibration='strict',show=False)
    for row in r.data.to_dict('records'):
        params=json.loads(row['crystal_parameters']); assert params[key]==row['x']
        assert row['value']==m.Calculator('strict').calculate(s,crystal_model=row['crystal_model'],crystal_parameters=params,outputs=['eta_r_c'])['eta_r_c']


def test_surface_shared_scale():
    s=m.example(); r=m.plot3d(s,x='Temperature',y='H2O',x_range=(900,1100,100),y_range=(0,2,1),melt='Giordano2008',opacity={'Basalt':.4},show=False)
    assert len(r.data)==27 and len(r.figure.axes)==2 and len(r.ax.collections)==6
    assert [t.get_text() for t in r.ax.get_legend().get_texts()]==[s.name for s in s]
    for row in r.data.to_dict('records'):
        point=deepcopy(next(item for item in s if item.name==row['Sample'])); point.temperature=row['x'];point.H2O=row['y']
        assert row['value']==m.melt(point,model='Giordano2008').iloc[0].log10_eta_m
    r.figure.canvas.draw()


def test_compare_melt():
    r=m.compare(m.example()[0],x='Temperature',start=1000,stop=1200,step=100,models=['Giordano2008','Shaw1972','HuiZhang2007'],show=False)
    assert len(r.data)==9 and len(r.ax.lines)==3
    for row in r.data.to_dict('records'):
        s=m.example()[0];s.temperature=row['x'];assert row['value']==m.melt(s,model=row['melt_model']).iloc[0].log10_eta_m


def test_compare_crystal():
    r=m.compare(m.example()[0],x='Crystals',start=10,stop=20,step=5,models=['Roscoe1952',m.Krieger1959(phi_m=.6)],melt='Giordano2008',output='melt + crystals',show=False)
    assert len(r.data)==6 and r.data.output.unique().tolist()==['log10_eta_mc']


def test_compare_regimes():
    r=m.compare(m.example()[0],x='Vesicles',start=5,stop=15,step=5,models=[m.Mader2013(mode='low Ca'),m.Mader2013(mode='high Ca')],show=False)
    assert r.data.series.nunique()==2 and r.data.output.unique().tolist()==['eta_r_b']


def test_strict_gaps():
    s=m.example()[0]
    with pytest.warns(RuntimeWarning,match='NaN'):
        r=m.plot2d(s,x='Crystals',start=0,stop=30,step=10,crystal=m.Vona2011(rp=6),calibration='strict',show=False)
    assert r.data.value.isna().tolist()==[True,False,False,True]
    assert r.data.iloc[0].calibration_status=='blocked_calibration' and r.data.iloc[0].error
    assert np.isnan(r.ax.lines[0].get_ydata()[0])
    with pytest.raises(m.CalibrationError): m.plot2d(s,x='Crystals',start=0,stop=30,step=10,crystal=m.Vona2011(rp=6),calibration='strict',on_error='raise',show=False)


def test_warn_and_ignore():
    kwargs=dict(x='Crystals',start=10,stop=20,step=10,crystal=m.Vona2011(),show=False)
    with pytest.warns(m.CalibrationWarning): a=m.plot2d(m.example()[0],**kwargs)
    b=m.plot2d(m.example()[0],**kwargs,calibration='ignore')
    assert a.data.value.tolist()==b.data.value.tolist()
    assert a.data.calibration_warnings.ne('').all() and b.data.calibration_warnings.eq('').all()


def test_hard_constraints():
    with pytest.warns(RuntimeWarning):
        r=m.plot2d(m.example()[0],x='Vesicles',start=10,stop=60,step=50,vesicle='Mackenzie1950',calibration='ignore',show=False)
    assert r.data.value.isna().tolist()==[False,True]


def test_surface_holes():
    with pytest.warns(RuntimeWarning):
        r=m.plot3d(m.example()[0],x='Temperature',y='Crystals',x_range=(1000,1100,50),y_range=(0,30,10),melt='Giordano2008',crystal=m.Vona2011(rp=6),calibration='strict',show=False)
    assert r.data.value.isna().sum()==6
    r.figure.canvas.draw()


def test_fixed_and_descending():
    r=m.plot2d(m.example()[0],x='Temperature',start=1100,stop=1000,step=30,melt='Giordano2008',fixed={'H2O':2},show=False)
    assert r.data.x.tolist()==[1100,1070,1040,1010,1000] and r.data.H2O.eq(2).all()

@pytest.mark.parametrize('ext',['png','svg','pdf'])
def test_export_figure(tmp_path,ext):
    r=m.plot2d(m.example()[0],x='Temperature',start=1000,stop=1100,step=50,melt='Giordano2008',show=False,save=tmp_path/f'fig.{ext}')
    assert (tmp_path/f'fig.{ext}').stat().st_size>100

@pytest.mark.parametrize('ext',['csv','xlsx'])
def test_export_data(tmp_path,ext):
    r=m.plot2d(m.example()[0],x='Temperature',start=1000,stop=1100,step=50,melt='Giordano2008',show=False,export=tmp_path/f'data.{ext}')
    d=(pd.read_csv if ext=='csv' else pd.read_excel)(tmp_path/f'data.{ext}')
    assert d.value.tolist()==pytest.approx(r.data.value.tolist()) and len(d)==len(r.data)

@pytest.mark.parametrize('changes',[{'step':0},{'start':-1},{'x':'unknown'},{'x':'Crystals'},{'fixed':{'Temperature':1100}},{'step':1e-10},{'output':'eta_r_c'}])
def test_bad_args(changes):
    kwargs=dict(x='Temperature',start=1000,stop=1200,step=50,melt='Giordano2008',show=False);kwargs.update(changes)
    with pytest.raises(ValueError): m.plot2d(m.example()[0],**kwargs)


def test_fixed_water():
    with pytest.raises(ValueError,match='fixed H2O'): m.plot2d(m.example()[0],x='H2O',start=0,stop=2,step=1,melt='Stopponi2026',show=False)


def test_compare_mixed_groups():
    with pytest.raises(ValueError,match='same phase'): m.compare(m.example()[0],x='Temperature',start=1000,stop=1100,step=50,models=['Giordano2008','Roscoe1952'],show=False)
