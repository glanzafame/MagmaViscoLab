import math
from copy import deepcopy
from io import BytesIO
import runpy
from pathlib import Path
import numpy as np
import pandas as pd
import pytest
import magmaviscolab as mvl
import web_core as c
from charts import line_chart,surface_chart,MESH_COLORS

REF=runpy.run_path(str(Path(__file__).with_name('reference_examples.py')))
@pytest.fixture
def cfg():
    s=c.defaults(); s['crystal']=c.choice('Vona2011',rp=6); return s

@pytest.mark.parametrize('alias,oxides,t,expected',REF['MELT_CASES'])
def test_melt(alias,oxides,t,expected,cfg):
    s=mvl.Sample.from_composition(oxides,temperature=t,name=alias); cfg['melt']=c.choice(alias)
    r=c.run([s],[('',cfg)],['log10_eta_m'],'strict').iloc[0]
    assert not r.error and r.value==pytest.approx(expected,abs=1e-9,rel=0)

@pytest.mark.parametrize('model,expected',REF['CRYSTAL_CASES'])
def test_crystals(model,expected,cfg):
    cfg['crystal']=c.choice(model.alias,**model.parameters)
    r=c.run([mvl.example()[0]],[('',cfg)],['log10_eta_mc'],'strict').iloc[0]
    assert not r.error and r.value==pytest.approx(expected,abs=1e-9,rel=0)

@pytest.mark.parametrize('model,expected',REF['VESICLE_CASES'])
def test_bubbles(model,expected,cfg):
    cfg['vesicle']=c.choice(model.alias,**model.parameters)
    r=c.run([mvl.example()[0]],[('',cfg)],['log10_eta_mb'],'strict').iloc[0]
    assert not r.error and r.value==pytest.approx(expected,abs=1e-9,rel=0)

def test_all(cfg):
    samples=mvl.example(); f=c.run(samples,[('',cfg)],list(c.OUTPUTS),'strict')
    expected=mvl.calculate(samples,melt=mvl.Giordano2008(),crystal=mvl.Vona2011(rp=6),vesicle=mvl.Mader2013(),calibration='strict')
    wide=f.pivot(index='Sample',columns='output',values='value').reindex(index=expected.Sample,columns=list(c.OUTPUTS))
    np.testing.assert_allclose(wide.to_numpy(),expected[list(c.OUTPUTS)].to_numpy(),rtol=0,atol=1e-12)
    assert len(f)==18 and not f.error.any()

@pytest.mark.parametrize('policy,status,finite',[('strict','blocked_calibration',False),('warning','outside_calibration',True),('ignore','not_assessed',True)])
def test_policy(policy,status,finite,cfg):
    s=mvl.example()[0];s.H2O=9
    r=c.run([s],[('',cfg)],['log10_eta_m'],policy).iloc[0]
    assert bool(np.isfinite(r.value))==finite and r.status==status

@pytest.mark.parametrize('policy',['strict','warning','ignore'])
def test_invalid_fraction(policy,cfg):
    s=mvl.example()[0];s.crystals=60;s.Vesicles=40
    r=c.run([s],[('',cfg)],['log10_eta_m','log10_eta_mcb'],policy)
    assert np.isfinite(r.value.iloc[0]) and np.isnan(r.value.iloc[1]) and r.error.iloc[1]

def test_fixed(cfg):
    alias,oxides,t,expected=next(r for r in REF['MELT_CASES'] if r[0]=='Valdivia2025'); s=mvl.Sample.from_composition({**oxides,'H2O':2},temperature=t,name=alias);cfg['melt']=c.choice(alias)
    bad=c.run([s],[('',cfg)],['log10_eta_m'],'ignore'); assert bad.error.iloc[0]
    good=c.run([s],[('',cfg)],['log10_eta_m'],'strict',force_fixed=True); assert good.value.iloc[0]==pytest.approx(expected,abs=1e-9); assert s.H2O==2 and good.H2O.iloc[0]==0
    assert 'H₂O' not in c.available_axes([cfg],'log10_eta_m')

def test_sweep(cfg):
    s=mvl.example()[0];x=('Temperature',c.range_values('Temperature',1100,1000,40)); y=('Crystals',c.range_values('Crystals',10,20,5)); orig=deepcopy(cfg)
    f=c.run([s],[('',cfg)],['log10_eta_mcb'],'strict',x=x,y=y)
    assert len(f)==len(x[1])*len(y[1]); assert x[1][-1]==1000
    for _,r in f.iterrows():
        q=deepcopy(s);q.temperature=r.Temperature;q.crystals=r.Crystals
        expected=mvl.magma(q,melt=mvl.Giordano2008(),crystal=mvl.Vona2011(rp=6),vesicle=mvl.Mader2013(),calibration='strict').log10_eta_mcb.iloc[0]
        assert r.value==pytest.approx(expected,abs=1e-12,rel=0)
    fig=surface_chart(f,x[0],y[0],'log10_eta_mcb',s.name); assert fig.data[0].z.shape==(len(y[1]),len(x[1])); assert cfg==orig and s.temperature==1150

def test_2d_compare(cfg):
    s=mvl.example(); a=deepcopy(cfg);b=deepcopy(cfg);b['melt']=c.choice('Shaw1972');x=('Temperature',c.range_values('Temperature',1000,1100,50))
    f=c.run(s,[('Giordano',a),('Shaw',b)],['log10_eta_m'],'warning',x=x); assert len(f)==18 and f.series.nunique()==6
    fig=line_chart(f,x[0],'log10_eta_m');assert len(fig.data)==6 and not fig.data[0].connectgaps
    for _,r in f.iterrows():
        q=next(k for k in s if k.name==r.Sample).copy();q.temperature=r.Temperature
        e=mvl.melt(q,model=r.melt_model).log10_eta_m.iloc[0];assert r.value==pytest.approx(e,abs=1e-12,rel=0)

def test_strain(cfg):
    s=mvl.example()[0]; x=(c.STRAIN,c.range_values(c.STRAIN,.05,.15,.05)); f=c.run([s],[('',cfg)],['eta_r_c'],'strict',x=x)
    assert f.value.nunique()==3 and cfg['crystal']['parameters']['gamma']==.1
    assert c.STRAIN not in c.available_axes([cfg],'log10_eta_m')
    cfg['crystal']=c.choice('Costa2009');assert c.STRAIN not in c.available_axes([cfg],'eta_r_c')

def test_import_export(cfg):
    for suffix in ('.xlsx','.csv'):
        f=c.import_samples(c.template_bytes(suffix),'sample'+suffix); assert len(c.parse_frame(f))==3
        data=c.excel_bytes(f) if suffix=='.xlsx' else c.csv_bytes(f);again=c.import_samples(data,'sample'+suffix);pd.testing.assert_frame_equal(f,again)
    result=c.run(mvl.example(),[('',cfg)],list(c.OUTPUTS),'strict'); recovered=pd.read_excel(BytesIO(c.excel_bytes(result)))
    np.testing.assert_allclose(recovered.value,result.value,atol=1e-12,rtol=0)
    assert 'calibration_details' in recovered and 'MVL_version' in recovered

def test_normalization():
    s=mvl.example()[0]; n=c.normalize([s])[0];assert sum(getattr(n,k) for k in mvl.OXIDES)==pytest.approx(100,abs=.007);assert n is not s

@pytest.mark.parametrize('start,end,step',[(100,200,0),(0,2001,10),(1,2,1e-20),(float('nan'),1,1)])
def test_bad_range(start,end,step):
    with pytest.raises(ValueError): c.range_values('Temperature',start,end,step)

def test_duplicate_names():
    f=c.sample_frame(mvl.example());f.loc[1,'Sample']=f.loc[0,'Sample']
    with pytest.raises(ValueError):c.parse_frame(f)

def test_budget(cfg):
    with pytest.raises(ValueError):c.run(mvl.example(),[('',cfg)],list(c.OUTPUTS),'strict',x=('Temperature',np.arange(2000)))

def test_computed_fields(cfg):
    cfg['melt']=c.choice('DiGenova2023'); r=c.computed_fields(mvl.example()[0],cfg);assert r and all('Parameter' in x for x in r)

def test_surface_overlay_shared_coloraxis(cfg):
    samples=mvl.example(); x=('Temperature',np.array([1000.,1100.,1200.])); y=('H₂O',np.array([0.,1.,2.]))
    f=c.run(samples,[('',cfg)],['log10_eta_mcb'],'strict',x=x,y=y)
    before=f.copy(deep=True); names=[s.name for s in samples]
    fig=surface_chart(f,x[0],y[0],'log10_eta_mcb',names,opacities={'Basalt':.4,'Andesite':.6,'Rhyolite':.8},show_mesh=True,mesh_colors={'Basalt':'#123456'},show_grid=False)
    surfaces=[t for t in fig.data if t.type=='surface']; meshes=[t for t in fig.data if t.type=='scatter3d']
    assert [t.name for t in surfaces]==names and len(meshes)==3
    assert [t.opacity for t in surfaces]==[.4,.6,.8]
    assert all(t.coloraxis=='coloraxis' and not t.connectgaps and not t.showlegend for t in surfaces)
    assert all(t.legendgroup==m.legendgroup and m.showlegend and m.name==t.name for t,m in zip(surfaces,meshes))
    assert meshes[0].line.color=='#123456' and not fig.layout.scene.xaxis.showgrid
    for t in surfaces:
        original=f[f.series==t.name].pivot(index='axis_'+y[0],columns='axis_'+x[0],values='value').reindex(index=y[1],columns=x[1])
        np.testing.assert_allclose(t.z,original.to_numpy(),equal_nan=True,rtol=0,atol=0)
    assert fig.layout.coloraxis.cmin==f.value.min() and fig.layout.coloraxis.cmax==f.value.max()
    single=surface_chart(f,x[0],y[0],'log10_eta_mcb',['Andesite'],show_colorbar=False)
    assert len(single.data)==2 and single.layout.coloraxis.cmin==fig.layout.coloraxis.cmin and single.layout.coloraxis.cmax==fig.layout.coloraxis.cmax
    assert not single.layout.coloraxis.showscale
    assert len(surface_chart(f,x[0],y[0],'log10_eta_mcb',[]).data)==0
    assert 'plotly' in fig.to_html(full_html=True,include_plotlyjs=True).lower()
    pd.testing.assert_frame_equal(before,f)
    assert c.csv_bytes(before)==c.csv_bytes(f)


def test_surface_overlay_gaps_and_output_isolation(cfg):
    x=('Temperature',np.array([1000.,1100.])); y=('H₂O',np.array([0.,9.]))
    f=c.run(mvl.example()[:2],[('',cfg)],['log10_eta_m','eta_r_c'],'strict',x=x,y=y)
    # Strict Giordano calibration blocks H2O=9 but crystal-only factors remain finite.
    fig=surface_chart(f,x[0],y[0],'log10_eta_m',['Basalt','Andesite'],show_mesh=True)
    surfaces=[t for t in fig.data if t.type=='surface']
    assert len(surfaces)==2 and all(np.isnan(t.z[1,:]).all() for t in surfaces)
    assert all(not t.connectgaps for t in fig.data)
    expected=f.loc[f.output=='log10_eta_m','value']; assert fig.layout.coloraxis.cmin==expected.min() and fig.layout.coloraxis.cmax==expected.max()
    fig2=surface_chart(f,x[0],y[0],'eta_r_c',['Basalt','Andesite'])
    assert all(np.isfinite(t.z).all() for t in fig2.data if t.type=='surface')


def test_surface_constant_and_all_invalid_color_range(cfg):
    x=('Temperature',np.array([1000.,1100.])); y=('H₂O',np.array([0.,1.]))
    f=c.run(mvl.example()[:1],[('',cfg)],['eta_r_b'],'strict',x=x,y=y)
    fig=surface_chart(f,x[0],y[0],'eta_r_b','Basalt')
    assert fig.layout.coloraxis.cmin<f.value.iloc[0]<fig.layout.coloraxis.cmax
    f.loc[:,'value']=np.nan
    fig=surface_chart(f,x[0],y[0],'eta_r_b','Basalt')
    assert np.isnan(fig.data[0].z).all() and fig.layout.coloraxis.cmin==0 and fig.layout.coloraxis.cmax==1


def test_display_notation_preserves_export(cfg):
    f=c.run(mvl.example()[:1],[('',cfg)],list(c.OUTPUTS),'strict')
    before=f.copy(deep=True)
    shown=c.display_results(f)
    assert shown.Output.tolist()==list(c.OUTPUTS.values())
    assert all('log₁₀ η' in label and '(Pa s)' in label for label in list(c.RESULT_LABELS.values())[:4])
    assert all('eta' not in label and ' / Pa s' not in label for label in c.OUTPUTS.values())
    wide=f.pivot(index='Sample',columns='output',values='value')
    assert set(c.display_results(wide).columns)==set(c.RESULT_LABELS.values())
    pd.testing.assert_frame_equal(f,before)
    assert c.csv_bytes(f)==c.csv_bytes(before)


def test_desktop_mesh_legend_and_labels(cfg):
    x=('Temperature',np.array([1000.,1100.])); y=('H₂O',np.array([0.,1.]))
    f=c.run(mvl.example()[:2],[('',cfg)],['log10_eta_m'],'strict',x=x,y=y)
    names=['Basalt','Andesite']
    for enabled in [True,False]:
        fig=surface_chart(f,x[0],y[0],'log10_eta_m',names,show_mesh=enabled)
        lines=[t for t in fig.data if t.type=='scatter3d']
        assert [t.name for t in lines]==names
        assert [t.line.color for t in lines]==MESH_COLORS[:2]
        assert all(t.showlegend and t.mode=='lines' for t in lines)
        assert all(t.legendgroup==t.name for t in fig.data)
        assert fig.layout.legend.groupclick=='togglegroup'
        assert fig.layout.scene.zaxis.title.text==c.HTML_LABELS['log10_eta_m']
        assert fig.layout.coloraxis.colorbar.title.text==c.HTML_LABELS['log10_eta_m']
        assert all(any(z is not None and np.isfinite(z) for z in t.z)==enabled for t in lines)
    line=line_chart(f[f['axis_'+y[0]]==0],x[0],'log10_eta_m')
    assert line.layout.yaxis.title.text==c.HTML_LABELS['log10_eta_m']


def test_true_subscripts_and_plain_labels():
    expected=['m','mc','mb','mcb','r,c','r,b']
    for (key,label),sub in zip(c.HTML_LABELS.items(),expected):
        assert f'η<sub>{sub}</sub>' in label
        assert ('log<sub>10</sub>' in label)==key.startswith('log10')
        assert '<sub>' not in c.RESULT_LABELS[key]
    assert c.OXIDE_LABELS['Fe2O3']=='Fe₂O₃'
    assert len(set(c.RESULT_LABELS.values()))==6


def test_scientific_text_correct_subscripts():
    formatted=c.scientific_text('φmax; φc; rp; Tg; ηr,max; sharpness; Fe2+/Fetot; H2O; <unsafe>')
    assert 'φ<sub>max</sub>' in formatted and 'φ<sub>c</sub>' in formatted
    assert 'r<sub>p</sub>' in formatted and 'T<sub>g</sub>' in formatted
    assert 'η<sub>r,max</sub>' in formatted and 'sharpness' in formatted
    assert 'Fe²⁺/Fe<sub>tot</sub>' in formatted and 'H₂O' in formatted
    assert '&lt;unsafe&gt;' in formatted and '<unsafe>' not in formatted


def test_web_guide_assets_and_download_contract():
    from PIL import Image
    import ast
    root=Path(__file__).resolve().parents[1]
    assets=root/'assets'; folder=assets/'web_guide'
    assert len(list(folder.glob('*.html')))==11
    assert (assets/'MVL_Web_User_Guide.pdf').read_bytes().startswith(b'%PDF')
    assert not list(assets.glob('MVL_Python_User_Guide.*'))
    with Image.open(assets/'MVL_favicon.png') as im: assert im.size==(64,64)
    code=(root/'app.py').read_text(encoding='utf-8'); ast.parse(code)
    assert 'Prepare XLSX' not in code and "page_icon=Image.open(ASSETS/'MVL_favicon.png')" in code
    assert "kind='summary'" in code and "kind='samples'" in code
    assert 'Download Web User Guide (PDF)' in code
    import re
    for chapter in folder.glob('*.html'):
        for path in re.findall(r'src="([^"\n]+)"',chapter.read_text(encoding='utf-8')):
            assert (folder/path).is_file(), (chapter,path)
