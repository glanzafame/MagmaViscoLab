"""Web presentation adapter. All rheological calculations use the unmodified MVL 1.1 API."""
from copy import deepcopy
from functools import lru_cache
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import html
import re
import math
import numpy as np
import pandas as pd
import magmaviscolab as mvl
from magmaviscolab.core.parameter_limits import PARAMETER_LIMITS

GROUPS = ('melt', 'crystal', 'vesicle')
# Plain-text widgets/dataframes cannot render arbitrary subscripts. Use clear
# phase names there; use true HTML subscripts in cards and Plotly titles.
RESULT_LABELS = {
    'log10_eta_m': 'log₁₀ η (Pa s) · Melt',
    'log10_eta_mc': 'log₁₀ η (Pa s) · Melt + crystals',
    'log10_eta_mb': 'log₁₀ η (Pa s) · Melt + vesicles',
    'log10_eta_mcb': 'log₁₀ η (Pa s) · Effective viscosity',
    'eta_r_c': 'η · Crystal relative viscosity',
    'eta_r_b': 'η · Vesicle relative viscosity',
}
SUBSCRIPTS = dict(zip(RESULT_LABELS, ('m','mc','mb','mcb','r,c','r,b')))
HTML_LABELS = {k: (f'log<sub>10</sub> η<sub>{sub}</sub> (Pa s)' if k.startswith('log10')
                   else f'η<sub>{sub}</sub>') for k,sub in SUBSCRIPTS.items()}
OUTPUTS = dict(RESULT_LABELS)
OUTPUT_NAMES = dict(zip(RESULT_LABELS, ('Melt','Melt + crystals','Melt + vesicles','Effective viscosity','Crystal relative viscosity','Vesicle relative viscosity')))
OXIDE_LABELS = {k: k.translate(str.maketrans('0123456789','₀₁₂₃₄₅₆₇₈₉')).replace('_','₋') for k in mvl.OXIDES}

def display_results(frame):
    """Human-readable display copy; never rename identifiers in saved/exported data."""
    labels={**OXIDE_LABELS, **RESULT_LABELS, 'series':'Series', 'output':'Output',
            'value':'Value', 'status':'Status', 'warnings':'Warnings', 'error':'Error',
            'fixed_input_overrides':'Fixed input overrides'}
    labels.update({'axis_'+k:v[1] for k,v in AXES.items()})
    out = frame.copy()
    if 'output' in out:
        out['output'] = out['output'].map(lambda k: OUTPUTS.get(k, k))
    return out.rename(columns=labels)

def scientific_text(text):
    # Escape model descriptions before adding controlled HTML notation.
    text=html.escape(str(text))
    symbols={'eta_r_max':'η<sub>r,max</sub>', 'ηr,max':'η<sub>r,max</sub>',
        'ηp':'η<sub>p</sub>', 'φmax':'φ<sub>max</sub>', 'φmb':'φ<sub>mb</sub>',
        'φm':'φ<sub>m</sub>', 'φc':'φ<sub>c</sub>', 'φb':'φ<sub>b</sub>',
        'Φm':'Φ<sub>m</sub>', 'Φc':'Φ<sub>c</sub>', 'Φb':'Φ<sub>b</sub>', 'φ*':'φ<sub>*</sub>',
        'Kr':'K<sub>r</sub>', 'rp':'r<sub>p</sub>', 'Tg':'T<sub>g</sub>',
        'XH₂O':'X<sub>H₂O</sub>', 'Fetot':'Fe<sub>tot</sub>', 'Fe2+':'Fe²⁺',
        'H2O':'H₂O', 'FeOtot':'FeO<sub>tot</sub>', 's−1':'s⁻¹',
        **OXIDE_LABELS}
    pattern=r'(?<!\w)(?:'+ '|'.join(re.escape(k) for k in sorted(symbols,key=len,reverse=True))+r')(?!\w)'
    return re.sub(pattern,lambda m:symbols[m.group(0)],text)

PHASES = {'log10_eta_m':('melt',), 'log10_eta_mc':('melt','crystal'), 'log10_eta_mb':('melt','vesicle'), 'log10_eta_mcb':GROUPS, 'eta_r_c':('crystal',), 'eta_r_b':('vesicle',)}
GROUP_OUTPUTS = {g:tuple(k for k,p in PHASES.items() if g in p) for g in GROUPS}
AXES = {'Temperature':('temperature','Temperature (°C)',(900.,1200.,50.)), 'H₂O':('H2O','H₂O (wt%)',(0.,4.,.5)), 'Crystals':('crystals','Crystals (vol%)',(0.,50.,5.)), 'Vesicles':('Vesicles','Vesicles (vol%)',(0.,50.,5.)), 'γ̇ (strain rate)':(None,'Strain rate (s⁻¹)',(.01,1.,.05))}
STRAIN = 'γ̇ (strain rate)'
FIXED = {'water':'H2O','temperature':'temperature','crystals':'crystals','vesicles':'Vesicles'}
COLUMNS = ['Sample',*mvl.OXIDES,'Temperature','Crystals','Vesicles']
MAX_SAMPLES=200
MAX_POINTS=20000
MAX_EVALUATIONS=30000  # web resource budget, measured in individual output evaluations

@lru_cache(maxsize=22)
def info(alias):
    return mvl.info(alias)

def aliases(group):
    return list(mvl.models(group)[group])

def choice(alias, **params):
    d=info(alias)
    if set(params)-set(d['parameters']): raise ValueError('Unknown model parameter')
    values={k:p['default'] for k,p in d['parameters'].items()}
    values.update(params)
    for k,v in values.items():
        opts=d['parameters'][k].get('options')
        if opts and v not in opts: raise ValueError(f'Invalid {k}: {v}')
        if not opts and not math.isfinite(float(v)): raise ValueError(f'Non-finite {k}')
    return {'alias':alias,'name':d['name'],'parameters':values}

def defaults():
    return {'melt':choice('Giordano2008'),'crystal':choice('Vona2011'),'vesicle':choice('Mader2013')}

def sample_row(s):
    return {'Sample':s.name,**{k:getattr(s,k) for k in mvl.OXIDES},'Temperature':s.temperature,'Crystals':s.crystals,'Vesicles':s.Vesicles}

def sample_frame(samples):
    return pd.DataFrame([sample_row(s) for s in samples],columns=COLUMNS)

def parse_frame(frame):
    frame=frame.copy(); frame.columns=[str(c).strip() for c in frame.columns]
    if frame.columns.duplicated().any(): raise ValueError('Duplicate column names')
    if not {'Sample','Temperature'}.issubset(frame.columns): raise ValueError('Sample and Temperature columns are required')
    if not 1<=len(frame)<=MAX_SAMPLES: raise ValueError(f'Provide 1–{MAX_SAMPLES} samples')
    if frame['Temperature'].isna().any() or any(not str(x).strip() for x in frame['Temperature']): raise ValueError('Temperature is required for every sample')
    samples=[]
    for i,row in enumerate(frame.to_dict('records'),start=1):
        try: samples.append(mvl.Sample.from_dict(row).validate())
        except (ValueError,TypeError,OverflowError) as e: raise ValueError(f'Row {i}: {e}') from e
    names=[s.name for s in samples]
    if any(not n.strip() for n in names) or len(set(names))!=len(names): raise ValueError('Sample names must be non-empty and unique')
    return samples

def import_samples(data,filename):
    suffix=Path(filename).suffix.lower()
    if suffix not in ('.csv','.xlsx'): raise ValueError('Upload an XLSX or CSV file')
    if len(data)>10*1024*1024: raise ValueError('Maximum upload size: 10 MB')
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/('input'+suffix); path.write_bytes(data)
        samples=mvl.load(path)
    if len(samples)>MAX_SAMPLES: raise ValueError(f'Maximum {MAX_SAMPLES} samples')
    return sample_frame(samples)

def template_bytes(suffix):
    with TemporaryDirectory() as tmp:
        p=mvl.template(Path(tmp)/('MVL_input'+suffix)); return p.read_bytes()

def normalize(samples):
    result=[]
    for original in samples:
        s=deepcopy(original); total=sum(getattr(s,k) for k in mvl.OXIDES)
        if not math.isfinite(total) or total<=0: raise ValueError(f'{s.name}: oxide total must be positive')
        for k in mvl.OXIDES: setattr(s,k,float(f'{getattr(s,k)/total*100:.3f}'))
        result.append(s.validate())
    return result

def validation(samples):
    rows=[]
    for s in samples:
        total=sum(getattr(s,k) for k in mvl.OXIDES)
        notes=[]
        if total<=0: notes.append('Zero oxide total')
        elif abs(total-100)>.5: notes.append('Oxide total differs from 100 wt% by >0.5')
        if s.crystals+s.Vesicles>=100: notes.append('No melt fraction for three-phase calculation')
        rows.append({'Sample':s.name,'Oxide total (wt%)':total,'Crystals + vesicles (vol%)':s.crystals+s.Vesicles,'Advisory':'; '.join(notes) or 'No advisory'})
    return pd.DataFrame(rows)

def excel_bytes(frame):
    # Disable formula interpretation of text cells, including imported sample names.
    with BytesIO() as b:
        with pd.ExcelWriter(b,engine='openpyxl') as w:
            frame.to_excel(w,index=False,sheet_name='MVL')
            for row in w.sheets['MVL'].iter_rows():
                for cell in row:
                    if cell.data_type=='f': cell.data_type='s'
        return b.getvalue()

def csv_bytes(frame):
    return frame.to_csv(index=False).encode('utf-8-sig')

def range_values(axis,start,end,step,max_points=MAX_POINTS):
    lo,hi=PARAMETER_LIMITS[axis]
    if not all(math.isfinite(x) for x in (start,end,step)) or step<=0: raise ValueError('Finite endpoints and positive step required')
    if not lo<=start<=hi or not lo<=end<=hi: raise ValueError(f'{axis}: endpoints must be in [{lo:g}, {hi:g}]')
    n=abs(end-start)/step
    if not math.isfinite(n) or n>=max_points: raise ValueError(f'Increase step: maximum {max_points:,} points per axis')
    direction=1 if end>=start else -1
    v=start+direction*step*np.arange(int(math.floor(n+1e-12))+1,dtype=float)
    if not np.isclose(v[-1],end,rtol=1e-12,atol=1e-12): v=np.append(v,end)
    else: v[-1]=end
    if len(v)>max_points or np.any(direction*np.diff(v)<=0): raise ValueError('Invalid range or step too small')
    return v

def strain_key(spec):
    return {'Caricchi2007':'strain_rate','Vona2011':'gamma'}.get(spec['alias'])

def available_axes(specs,output,comparison=False):
    phases=PHASES[output]; out=[]
    for axis in AXES:
        if axis in ('Temperature','H₂O') and 'melt' not in phases: continue
        if axis=='Crystals' and 'crystal' not in phases: continue
        if axis=='Vesicles' and 'vesicle' not in phases: continue
        if axis==STRAIN and ('crystal' not in phases or not any(strain_key(s['crystal']) for s in specs)): continue
        if axis=='H₂O' and not comparison and any('water' in (info(s['melt']['alias']).get('fixed_melt_physical_parameters') or {}) for s in specs): continue
        out.append(axis)
    return out

def apply_conditions(sample,settings,conditions,force_fixed=False):
    s=deepcopy(sample); settings=deepcopy(settings)
    for axis,value in conditions.items():
        value=float(value); lo,hi=PARAMETER_LIMITS[axis]
        if not math.isfinite(value) or not lo<=value<=hi: raise ValueError(f'{axis} outside physical limits')
        if axis==STRAIN:
            k=strain_key(settings['crystal'])
            if k: settings['crystal']['parameters'][k]=value
            # Strain-independent crystal models are constant across a strain sweep.
        else: setattr(s,AXES[axis][0],value)
    overrides={}
    if force_fixed:
        for k,value in (info(settings['melt']['alias']).get('fixed_melt_physical_parameters') or {}).items():
            attr=FIXED[k]; old=getattr(s,attr)
            if old!=float(value): overrides[attr]=[old,float(value)]
            setattr(s,attr,float(value))
    return s,settings,overrides

def evaluate(calc,sample,settings,outputs,policy,conditions=None,force_fixed=False,series=None):
    """Independent outputs, so invalid crystals do not hide valid melt results."""
    conditions=conditions or {}; s,settings,overrides=apply_conditions(sample,settings,conditions,force_fixed)
    common={**sample_row(s),'series':series or sample.name,'MVL_version':mvl.__version__,'calibration_policy':policy,'fixed_input_overrides':json.dumps(overrides),**{'axis_'+a:float(v) for a,v in conditions.items()}}
    for g in GROUPS:
        common[g+'_model']=settings[g]['name']; common[g+'_parameters']=json.dumps(settings[g]['parameters'],ensure_ascii=False,sort_keys=True)
    kwargs={k:settings[g][field] for g in GROUPS for field,k in [('name',g+'_model'),('parameters',g+'_parameters')]}
    rows=[]
    for output in outputs:
        try:
            r=calc.calculate(s,outputs=(output,),**kwargs)
            v=float(r[output]); meta=r['calibration']
            if not math.isfinite(v): raise ValueError('Non-finite result')
            row={'value':v,'status':meta['status'],'warnings':'\n'.join(meta['warnings']),'error':'','calibration_details':json.dumps(meta['models'],ensure_ascii=False)}
        except (ValueError,TypeError,ArithmeticError,RuntimeError) as e:
            row={'value':np.nan,'status':'blocked_calibration' if isinstance(e,mvl.CalibrationError) else 'error','warnings':'','error':str(e) or type(e).__name__,'calibration_details':''}
        rows.append({**common,'output':output,**row})
    return rows

def run(samples,specs,outputs,policy,x=None,y=None,fixed=None,force_fixed=False,progress=None):
    """specs = [(series label, full settings)]; x/y = (axis, values)."""
    if x and y and x[0]==y[0]: raise ValueError('Choose different X and Y variables')
    if x and fixed and x[0] in fixed or y and fixed and y[0] in fixed: raise ValueError('A swept axis cannot also be fixed')
    nx=len(x[1]) if x else 1; ny=len(y[1]) if y else 1
    count=len(samples)*len(specs)*nx*ny
    if not count or not outputs or count*len(outputs)>MAX_EVALUATIONS: raise ValueError(f'Maximum {MAX_EVALUATIONS:,} output evaluations per run; reduce grid, samples or outputs')
    calc=mvl.Calculator(policy,emit_warnings=False); rows=[]; done=0
    for s in samples:
        for name,settings in specs:
            for yy in (y[1] if y else [None]):
                for xx in (x[1] if x else [None]):
                    conditions=dict(fixed or {})
                    if x: conditions[x[0]]=xx
                    if y: conditions[y[0]]=yy
                    label=f'{s.name} · {name}' if name else s.name
                    rows.extend(evaluate(calc,s,settings,outputs,policy,conditions,force_fixed,label)); done+=1
                    if progress and (done%max(1,count//100)==0 or done==count): progress(done/count)
    return pd.DataFrame(rows)

def computed_fields(sample,settings,force_fixed=False):
    # Use the existing model preview methods; never reproduce coefficients here.
    calc=mvl.Calculator(emit_warnings=False)
    s,settings,_=apply_conditions(sample,settings,{},force_fixed)
    rows=[]
    for g in GROUPS:
        d=info(settings[g]['alias']); definitions=d.get('computed_fields') or {}
        if not definitions: continue
        manager=getattr(calc._engine,calc._engine.MODEL_MANAGERS[g]); model=manager.get_model(settings[g]['name'])
        for k, definition in definitions.items():
            try:
                value=float(getattr(model,definition['method'])(deepcopy(s)))
                if not math.isfinite(value): raise ValueError('Non-finite field')
                message=''
            except (AttributeError,KeyError,ValueError,TypeError,ArithmeticError,RuntimeError) as e:
                value=None; message=str(e)
            rows.append({'Model':settings[g]['name'],'Parameter':definition.get('label',k),'Value':value,'Note':message})
    return rows
