"""Regression tests for the simplified public API."""
from dataclasses import asdict
import json
import pandas as pd
import pytest
import magmaviscolab as mvl
from magmaviscolab.model_catalog import CATALOG

@pytest.mark.parametrize('alias', list(CATALOG))
def test_model_selector(alias):
    entry = CATALOG[alias]
    spec = getattr(mvl, alias)()
    assert spec.alias == alias
    data = mvl.info(alias)
    assert data['name'] == entry['name'] and data['equations']
    assert str(data)
    assert data['parameters'] == mvl.info(spec)['parameters']
    assert mvl.select(entry['name']) == spec
    assert alias in mvl.models(entry['group'])[entry['group']].values


def test_full_batch():
    samples = mvl.example()
    before = [asdict(s) for s in samples]
    results = mvl.calculate(samples, melt=mvl.Giordano2008(),
        crystal=mvl.Vona2011(rp=6, alpha=.06, gamma=.1), vesicle=mvl.Mader2013(mode='low Ca'), calibration='strict')
    assert len(results) == 3
    assert before == [asdict(s) for s in samples]
    for i, s in enumerate(samples):
        expected = mvl.calculate_all(s, melt_model='Giordano et al. (2008)',
            crystal_model='Vona et al. (2011)', crystal_parameters={'rp':6,'alpha':.06,'gamma':.1},
            vesicle_model='Mader et al. (2013)', vesicle_parameters={'mode':'low Ca (spherical vesicles)'}, calibration_policy='strict')
        for key in ('log10_eta_m','log10_eta_mc','log10_eta_mb','log10_eta_mcb','eta_r_c','eta_r_b'):
            assert results.loc[i,key] == expected[key]
        assert json.loads(results.loc[i,'calibration_details']) == expected['calibration']['models']

@pytest.mark.parametrize('mode', ['low Ca', 'high Ca'])
@pytest.mark.parametrize('alias', ['Mader2013', 'Pal2003'])
def test_capillary_mode(alias, mode):
    s = mvl.example()[0]
    spec = getattr(mvl, alias)(mode=mode)
    result = mvl.melt_bubbles(s, melt='Giordano2008', vesicle=spec)
    expected = mvl.melt_bubble_viscosity(s,melt_model='Giordano et al. (2008)',vesicle_model=CATALOG[alias]['name'],vesicle_parameters=spec.parameters)
    assert result.loc[0,'log10_eta_mb'] == expected['log10_eta_mb']


def test_short_functions():
    s = mvl.example()[0]
    m = 'Giordano2008'; c=mvl.Vona2011(rp=6); b='Mader2013'
    full = mvl.calculate(s,melt=m,crystal=c,vesicle=b)
    for fn,kwargs,key in [(mvl.melt,{'model':m},'log10_eta_m'),(mvl.melt_crystals,{'melt':m,'crystal':c},'log10_eta_mc'),(mvl.melt_bubbles,{'melt':m,'vesicle':b},'log10_eta_mb'),(mvl.magma,{'melt':m,'crystal':c,'vesicle':b},'log10_eta_mcb')]:
        assert fn(s,**kwargs).loc[0,key] == full.loc[0,key]
    assert mvl.calculate(s,melt=m).loc[0,'log10_eta_m'] == full.loc[0,'log10_eta_m']

@pytest.mark.parametrize('suffix', ['.csv','.xlsx'])
def test_file_roundtrip(tmp_path,suffix):
    p = mvl.template(tmp_path / ('input'+suffix))
    samples = mvl.load(p)
    assert [asdict(s) for s in samples] == [asdict(s) for s in mvl.example()]
    r = mvl.melt(samples,model='Giordano2008')
    out = tmp_path/('output'+suffix)
    if suffix=='.xlsx':
        r.to_excel(out,index=False); check=pd.read_excel(out)
    else:
        r.to_csv(out,index=False); check=pd.read_csv(out)
    assert list(check.Sample)==list(r.Sample)
    assert check.log10_eta_m.tolist() == pytest.approx(r.log10_eta_m.tolist())


def test_validation():
    s=mvl.example()[0]
    with pytest.raises(ValueError): mvl.melt(s,model='Vona2011')
    with pytest.raises(ValueError): mvl.melt(s,model='not-a-model')
    with pytest.raises(ValueError): mvl.melt(s,model=mvl.select('Giordano2008',typo=1))
    with pytest.raises(ValueError): mvl.melt_bubbles(s,melt='Giordano2008',vesicle=mvl.Mader2013(mode='wrong'))
    with pytest.raises(ValueError): mvl.melt([s,s],model='Giordano2008')


def test_policy():
    s=mvl.example()[0]
    # Default Vona aspect ratio 2.0 falls outside the checked interval.
    with pytest.raises(mvl.CalibrationError):
        mvl.melt_crystals(s,melt='Giordano2008',crystal='Vona2011',calibration='strict')
    with pytest.warns(mvl.CalibrationWarning):
        result=mvl.melt_crystals(s,melt='Giordano2008',crystal='Vona2011')
    assert result.loc[0,'calibration_status']=='outside_calibration'
    assert result.loc[0,'calibration_warnings']
    ignore=mvl.melt_crystals(s,melt='Giordano2008',crystal='Vona2011',calibration='ignore')
    assert result.loc[0,'log10_eta_mc']==ignore.loc[0,'log10_eta_mc']
    assert not ignore.loc[0,'calibration_warnings']
