from pathlib import Path
from dataclasses import asdict, replace
import csv
import json
import math
import pytest
import magmaviscolab as mvl

DATA = Path(__file__).with_name('equation_results.csv')
with DATA.open(encoding='utf-8-sig') as f:
    CASES = [r for r in csv.DictReader(f) if r['test_type'] == 'equation']

@pytest.mark.parametrize('case', CASES, ids=[r['model']+'-'+r['case'] for r in CASES])
def test_public_api_against_reference(case):
    sample = mvl.Sample(**json.loads(case['inputs']))
    group = case['group']
    calc = mvl.Calculator(case['policy'], emit_warnings=False)
    result = calc.calculate(sample, outputs=(case['quantity'],), **{
        group+'_model': case['model'], group+'_parameters': json.loads(case['parameters'])})
    assert math.isclose(result[case['quantity']], float(case['expected']), rel_tol=1e-9, abs_tol=1e-9)

@pytest.fixture
def basalt():
    return mvl.Sample.from_composition(dict(SiO2=49.5,TiO2=1.8,Al2O3=16.5,FeO=9.2,Fe2O3=2.1,
        MnO=.2,MgO=7.5,CaO=9.8,Na2O=2.5,K2O=.6,P2O5=.3,H2O=1.5),temperature=1150,crystals=20,vesicles=10)

M = dict(melt_model='Giordano et al. (2008)')
C = dict(crystal_model='Vona et al. (2011)',crystal_parameters={'rp':6.,'alpha':.06,'gamma':.1})
B = dict(vesicle_model='Mader et al. (2013)',vesicle_parameters={'mode':'low Ca (spherical vesicles)'})

def test_inventory_and_metadata():
    names = mvl.list_models()
    assert {k:len(v) for k,v in names.items()} == {'melt':10,'crystal':8,'vesicle':4}
    info=mvl.model_info('crystal','Vona et al. (2011)')
    assert set(info['parameters']) == {'rp','alpha','gamma'}
    info['parameters']['rp']['default']=-1
    assert mvl.model_info('crystal','Vona et al. (2011)')['parameters']['rp']['default'] > 0

def test_four_functions_and_all(basalt):
    before=asdict(basalt)
    r=mvl.calculate_all(basalt,**M,**C,**B,calibration_policy='strict')
    assert r['log10_eta_m']==mvl.melt_viscosity(basalt,**M)['log10_eta_m']
    assert r['log10_eta_mc']==mvl.melt_crystal_viscosity(basalt,**M,**C)['log10_eta_mc']
    assert r['log10_eta_mb']==mvl.melt_bubble_viscosity(basalt,**M,**B)['log10_eta_mb']
    assert r['log10_eta_mcb']==mvl.magma_viscosity(basalt,**M,**C,**B)['log10_eta_mcb']
    assert asdict(basalt)==before
    assert math.isclose(r['log10_eta_mcb'],r['log10_eta_m']+math.log10(r['eta_r_c']*r['eta_r_b']))

def test_model_defaults(basalt):
    calc=mvl.Calculator('ignore')
    info=calc.model_info('crystal',C['crystal_model'])
    defaults={k:v['default'] for k,v in info['parameters'].items()}
    assert calc.melt_crystal_viscosity(basalt,**M,crystal_model=C['crystal_model']) == calc.melt_crystal_viscosity(basalt,**M,crystal_model=C['crystal_model'],crystal_parameters=defaults)

def test_warning_and_strict(basalt):
    hot=replace(basalt,temperature=1600,H2O=2)
    model='Vetere et al. (2008)'
    with pytest.raises(mvl.CalibrationError):
        mvl.melt_viscosity(hot,melt_model=model,calibration_policy='strict')
    with pytest.warns(mvl.CalibrationWarning):
        r=mvl.melt_viscosity(hot,melt_model=model)
    assert r['calibration']['warnings']
    assert not mvl.melt_viscosity(hot,melt_model=model,calibration_policy='ignore')['calibration']['warnings']
    assert r['log10_eta_m']==mvl.melt_viscosity(hot,melt_model=model,calibration_policy='ignore')['log10_eta_m']

def test_hard_constraint(basalt):
    for policy in ('strict','warning','ignore'):
        with pytest.raises(ValueError):
            mvl.melt_viscosity(replace(basalt,temperature=350),melt_model='Vetere et al. (2008)',calibration_policy=policy)

def test_input_validation(basalt):
    with pytest.raises(ValueError): mvl.Sample.from_composition({'SIO2':50},temperature=1000)
    with pytest.raises(ValueError): mvl.melt_viscosity(replace(basalt,H2O=float('nan')),**M)
    with pytest.raises(ValueError): mvl.melt_viscosity(basalt,**M,melt_parameters={'typo':1})
    with pytest.raises(ValueError): mvl.magma_viscosity(replace(basalt,crystals=90, Vesicles=10),**M,**C,**B)
    with pytest.raises(ValueError): mvl.melt_viscosity(basalt,melt_model='Stopponi et al. (2026)')
