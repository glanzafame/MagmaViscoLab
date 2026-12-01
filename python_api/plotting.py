"""Optional plotting API. All points are evaluated by the existing Calculator."""
from collections.abc import Mapping
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
import json
import math
import warnings

import numpy as np
import pandas as pd

from .api import Calculator, CalibrationWarning
from .sample_api import Sample, OXIDES
from .simple import ModelSelection, _resolve, _validate_names, info
from .core.calibration_validator import CalibrationError
from .core.parameter_limits import PARAMETER_LIMITS

_AXES = {
    'Temperature': ('temperature', 'Temperature (°C)', 'Temperature'),
    'H2O': ('H2O', 'H₂O (wt%)', 'H₂O'),
    'Crystals': ('crystals', 'Crystals (vol%)', 'Crystals'),
    'Vesicles': ('Vesicles', 'Vesicles (vol%)', 'Vesicles'),
    'Strain rate': (None, 'Strain rate (s⁻¹)', 'γ̇ (strain rate)'),
}
_LABELS = {
    'log10_eta_m': r'$\log_{10}\,\eta_{m}$ (Pa s)',
    'log10_eta_mc': r'$\log_{10}\,\eta_{mc}$ (Pa s)',
    'log10_eta_mb': r'$\log_{10}\,\eta_{mb}$ (Pa s)',
    'log10_eta_mcb': r'$\log_{10}\,\eta_{mcb}$ (Pa s)',
    'eta_r_c': r'$\eta_{r,c}$', 'eta_r_b': r'$\eta_{r,b}$',
}
_ALIASES = {'melt':'log10_eta_m','melt + crystals':'log10_eta_mc',
            'melt + vesicles':'log10_eta_mb','melt + bubbles':'log10_eta_mb',
            'magma':'log10_eta_mcb','effective':'log10_eta_mcb',
            'three phases':'log10_eta_mcb','crystal relative':'eta_r_c',
            'vesicle relative':'eta_r_b'}
_MESH = ['#b94a36','#2f6f8f','#d49a2a','#5c8f5a','#7b5ea7','#57616b']
_STRAIN = {'Caricchi et al. (2007)':'strain_rate','Vona et al. (2011)':'gamma'}
_MAX_POINTS = 100_000

@dataclass
class PlotResult:
    """Figure, axes and full numerical table (including unsuccessful points)."""
    figure: object
    ax: object
    data: pd.DataFrame

    def show(self):
        """Display using the active Matplotlib backend."""
        _pyplot().show()

    def save(self, filename, *, dpi=300, **kwargs):
        """Save the figure, e.g. PNG, SVG or PDF."""
        path = Path(filename)
        self.figure.savefig(path, dpi=dpi, **kwargs)
        return path

    def export(self, filename):
        """Export all points and calculation metadata to CSV or XLSX."""
        path = Path(filename)
        if path.suffix.lower() == '.csv':
            self.data.to_csv(path, index=False, encoding='utf-8-sig')
        elif path.suffix.lower() == '.xlsx':
            with pd.ExcelWriter(path, engine='openpyxl') as writer:
                self.data.to_excel(writer, index=False, sheet_name='MVL')
                for row in writer.sheets['MVL'].iter_rows():
                    for cell in row:
                        if cell.data_type == 'f': cell.data_type = 's'
        else:
            raise ValueError('Use a .csv or .xlsx extension.')
        return path


def _pyplot():
    try:
        import matplotlib.pyplot as plt
    except ImportError as exc:
        raise ImportError('Plotting requires Matplotlib. Install with: python -m pip install matplotlib') from exc
    return plt


def _axis(name):
    key = str(name).strip().casefold()
    aliases = {'h₂o':'H2O', 'water':'H2O','strain_rate':'Strain rate',
               'γ̇':'Strain rate','γ̇ (strain rate)':'Strain rate','bubbles':'Vesicles'}
    if key in aliases:
        return aliases[key]
    for a in _AXES:
        if a.casefold() == key:
            return a
    raise ValueError(f'Unknown axis {name!r}. Choose {list(_AXES)}.')


def _condition(axis, value):
    value = float(value)
    lo, hi = PARAMETER_LIMITS[_AXES[axis][2]]
    if not math.isfinite(value) or not lo <= value <= hi:
        raise ValueError(f'{axis} must be in [{lo:g}, {hi:g}].')
    return value


def _range(axis, start, stop, step):
    start, stop = _condition(axis,start), _condition(axis,stop)
    step = float(step)
    if not math.isfinite(step) or step <= 0:
        raise ValueError('step must be finite and positive (also for descending ranges).')
    n = abs(stop-start)/step
    if not math.isfinite(n) or n >= _MAX_POINTS:
        raise ValueError('Too many points; increase step.')
    direction = 1 if stop >= start else -1
    values = start + direction*step*np.arange(int(math.floor(n+1e-12))+1)
    if abs(values[-1]-stop) <= min(step*1e-7, max(abs(stop),1)*1e-12):
        values[-1] = stop
    else:
        values = np.append(values,stop)
    if np.any(direction*np.diff(values) <= 0):
        raise ValueError('Step is too small to represent distinct points.')
    return values


def _samples(samples):
    if isinstance(samples,Sample):
        samples = [samples]
    if isinstance(samples,(str,bytes,Mapping,pd.DataFrame)):
        raise TypeError('Pass a Sample or iterable of Samples; use mvl.load for files.')
    items = list(samples)
    if not items or not all(isinstance(s,Sample) for s in items):
        raise ValueError('Pass at least one magmaviscolab.Sample.')
    _validate_names(items)
    return [deepcopy(s).validate() for s in items]


def _settings(calc,melt,crystal,vesicle):
    settings={}
    for group, model in [('melt',melt),('crystal',crystal),('vesicle',vesicle)]:
        if model is not None:
            name, params = _resolve(calc,group,model)
            settings[group+'_model']=name
            settings[group+'_parameters']=params
    return settings


def _output(calc, settings, output):
    if output is None:
        groups = {k[:-6] for k in settings if k.endswith('_model')}
        if 'melt' in groups:
            output = 'log10_eta_m'+('c' if 'crystal' in groups else '')+('b' if 'vesicle' in groups else '')
        elif groups == {'crystal'}: output = 'eta_r_c'
        elif groups == {'vesicle'}: output = 'eta_r_b'
        else: raise ValueError('Specify a model or an explicit output.')
    output = _ALIASES.get(str(output).casefold(),output)
    phases = calc._engine.OUTPUT_PHASES.get(output)
    if phases is None:
        raise ValueError(f'Unknown output {output!r}. Choose {list(_LABELS)}.')
    if any(g+'_model' not in settings for g in phases):
        raise ValueError(f'{output} requires models for {", ".join(phases)}.')
    return output


def _fixed(fixed, axes):
    result={}
    for key, value in (fixed or {}).items():
        a=_axis(key)
        if a in axes or a in result:
            raise ValueError(f'{a} cannot be both fixed and swept or specified twice.')
        result[a]=_condition(a,value)
    return result


def _check_axes(calc, specs, output, axes):
    phases=calc._engine.OUTPUT_PHASES[output]
    for a in axes:
        phase={'Temperature':'melt','H2O':'melt','Crystals':'crystal','Vesicles':'vesicle','Strain rate':'crystal'}[a]
        if phase not in phases:
            raise ValueError(f'{a} does not affect {output}. Select an appropriate output.')
        if a=='Strain rate' and not any(s.get('crystal_model') in _STRAIN for _,s in specs):
            raise ValueError('Strain rate requires a strain-dependent crystal model (Caricchi2007 or Vona2011).')
        if a=='H2O' and all('water' in (calc.model_info('melt',s['melt_model']).get('fixed_melt_physical_parameters') or {}) for _,s in specs):
            raise ValueError('Selected melt models require fixed H2O; choose another axis.')


def _evaluate(calc, samples, specs, output, x, xv, *, y=None, yv=None, fixed=None, on_error='gap'):
    if on_error not in ('gap','raise'):
        raise ValueError("on_error must be 'gap' or 'raise'.")
    if len(samples)*len(specs)*len(xv)*(len(yv) if y is not None else 1)>_MAX_POINTS:
        raise ValueError(f'Maximum {_MAX_POINTS:,} evaluations per call; reduce grid or samples.')
    rows=[]
    for s in samples:
        for label, settings in specs:
            for yy in (yv if y is not None else [None]):
                for xx in xv:
                    point=deepcopy(s); cfg=deepcopy(settings)
                    conditions={**(fixed or {}),x:float(xx)}
                    if y is not None: conditions[y]=float(yy)
                    for a,value in conditions.items():
                        attr=_AXES[a][0]
                        if attr is not None: setattr(point,attr,value)
                        else:
                            k=_STRAIN.get(cfg.get('crystal_model'))
                            if k: cfg['crystal_parameters'][k]=value
                    row={'Sample':s.name,'series':f'{s.name} · {label}' if label else s.name,
                         'compared_model':label,'output':output,'x_variable':x,'y_variable':y or '',
                         'x':float(xx),'y':float(yy) if y is not None else np.nan,
                         **{k:getattr(point,k) for k in OXIDES},
                         'Temperature':point.temperature,'Crystals':point.crystals,'Vesicles':point.Vesicles,
                         'fixed_conditions':json.dumps(fixed or {},ensure_ascii=False),
                         **{k:json.dumps(v,ensure_ascii=False,sort_keys=True) if isinstance(v,dict) else v for k,v in cfg.items()}}
                    try:
                        r=calc.calculate(point,outputs=(output,),**cfg)
                        value=float(r[output]); meta=r['calibration']
                        if not math.isfinite(value): raise ValueError('Non-finite result.')
                        row.update(value=value,calibration_status=meta['status'],calibration_warnings='\n'.join(meta['warnings']),
                                   calibration_details=json.dumps(meta['models'],ensure_ascii=False),error='')
                    except (ValueError,TypeError,ArithmeticError,RuntimeError) as exc:
                        if on_error=='raise': raise
                        row.update(value=np.nan,calibration_status='blocked_calibration' if isinstance(exc,CalibrationError) else 'error',
                                   calibration_warnings='',calibration_details='',error=str(exc) or type(exc).__name__)
                    rows.append(row)
    frame=pd.DataFrame(rows)
    from . import __version__
    frame['MVL_version']=__version__
    # Policy comes from the caller; Calculator normalises it internally.
    frame['calibration_policy']=calc._engine.calibration_policy
    frame[output]=frame['value']
    invalid=int(frame.value.isna().sum()); warned=int(frame.calibration_warnings.ne('').sum())
    if invalid:
        warnings.warn(f'{invalid}/{len(frame)} plot points could not be calculated; kept as NaN. See result.data.error.',RuntimeWarning,stacklevel=3)
    if warned:
        warnings.warn(f'{warned}/{len(frame)} plot points have calibration warnings. See result.data.calibration_warnings.',CalibrationWarning,stacklevel=3)
    return frame


def _finish(result,show,save,export):
    if save is not None: result.save(save)
    if export is not None: result.export(export)
    if show: result.show()
    return result


def _line(frame,x,output,*,title,figsize,colors,styles,grid,legend,log_x):
    plt=_pyplot(); fig,ax=plt.subplots(figsize=figsize,layout='constrained')
    for name,g in frame.groupby('series',sort=False):
        kwargs=dict((styles or {}).get(name,{}))
        if name in (colors or {}): kwargs.setdefault('color',colors[name])
        ax.plot(g.x,g.value,label=name,**kwargs)
    ax.set(xlabel=_AXES[x][1],ylabel=_LABELS[output],title=title or '')
    if log_x: ax.set_xscale('log')
    ax.grid(grid,alpha=.25) if grid else ax.grid(False)
    if legend: ax.legend()
    return PlotResult(fig,ax,frame)


def plot2d(samples, *, x, start, stop, step, melt=None, crystal=None, vesicle=None,
           output=None, fixed=None, calibration='warning', on_error='gap', title=None,
           figsize=(8,5), colors=None, styles=None, grid=True, legend=True, log_x=False,
           show=True, save=None, export=None):
    """Plot one swept variable for one or more samples. Return PlotResult."""
    _pyplot(); x=_axis(x); xv=_range(x,start,stop,step)
    if log_x and np.any(xv<=0): raise ValueError('Logarithmic X requires positive values.')
    calc=Calculator(calibration,emit_warnings=False); cfg=_settings(calc,melt,crystal,vesicle)
    output=_output(calc,cfg,output); specs=[('',cfg)]; fixed=_fixed(fixed,[x]); _check_axes(calc,specs,output,[x])
    frame=_evaluate(calc,_samples(samples),specs,output,x,xv,fixed=fixed,on_error=on_error)
    return _finish(_line(frame,x,output,title=title,figsize=figsize,colors=colors,styles=styles,grid=grid,legend=legend,log_x=log_x),show,save,export)


def plot3d(samples, *, x, y, x_range, y_range, melt=None, crystal=None, vesicle=None,
           output=None, fixed=None, calibration='warning', on_error='gap', title=None,
           figsize=(10,7), cmap='viridis', opacity=.85, mesh=True, mesh_colors=None,
           grid=True, legend=True, colorbar=True, elev=25, azim=-60,
           show=True, save=None, export=None):
    """Overlay sample surfaces with a common viscosity color scale and mesh legend."""
    plt=_pyplot(); from matplotlib.colors import Normalize
    from matplotlib.cm import ScalarMappable
    from matplotlib.lines import Line2D
    x,y=_axis(x),_axis(y)
    if x==y: raise ValueError('Choose two different axes.')
    xv,yv=_range(x,*x_range),_range(y,*y_range)
    if len(xv)<2 or len(yv)<2: raise ValueError('A 3D surface requires at least two points per axis.')
    calc=Calculator(calibration,emit_warnings=False); cfg=_settings(calc,melt,crystal,vesicle)
    output=_output(calc,cfg,output); specs=[('',cfg)]; fixed=_fixed(fixed,[x,y]); _check_axes(calc,specs,output,[x,y])
    frame=_evaluate(calc,_samples(samples),specs,output,x,xv,y=y,yv=yv,fixed=fixed,on_error=on_error)
    fig=plt.figure(figsize=figsize,layout='constrained'); ax=fig.add_subplot(111,projection='3d')
    values=frame.value.dropna(); lo,hi=(float(values.min()),float(values.max())) if len(values) else (0.,1.)
    if lo==hi:
        pad=max(abs(lo)*1e-9,1e-9); lo-=pad; hi+=pad
    norm=Normalize(lo,hi); xx,yy=np.meshgrid(xv,yv); handles=[]; had_data=False
    for i,(name,g) in enumerate(frame.groupby('series',sort=False)):
        z=g.pivot(index='y',columns='x',values='value').reindex(index=yv,columns=xv).to_numpy(dtype=float)
        color=(mesh_colors or {}).get(name,_MESH[i%len(_MESH)])
        alpha=float(opacity.get(name,.85) if isinstance(opacity,Mapping) else opacity)
        if not math.isfinite(alpha) or not 0<=alpha<=1: raise ValueError('Opacity must be between 0 and 1.')
        # Mask every quadrilateral touching an invalid point, rather than allowing
        # Matplotlib to join its remaining valid vertices across a failed cell.
        from mpl_toolkits.mplot3d.art3d import Poly3DCollection
        from matplotlib import colormaps
        valid=np.isfinite(z[:-1,:-1]) & np.isfinite(z[1:,:-1]) & np.isfinite(z[:-1,1:]) & np.isfinite(z[1:,1:])
        coords=np.stack((xx,yy,z),axis=-1)
        quads=np.stack((coords[:-1,:-1],coords[:-1,1:],coords[1:,1:],coords[1:,:-1]),axis=-2)[valid]
        if len(quads):
            facecolors=colormaps[cmap](norm(quads[:,:,2].mean(axis=1)))
            poly=Poly3DCollection(quads,facecolors=facecolors,edgecolors='none',alpha=alpha)
            ax.add_collection3d(poly)
        if np.isfinite(z).any():
            ax.auto_scale_xyz(xx[np.isfinite(z)],yy[np.isfinite(z)],z[np.isfinite(z)],had_data=had_data)
            had_data=True
            if mesh:
                ax.plot_wireframe(xx,yy,z,rcount=min(len(yv),19),ccount=min(len(xv),19),color=color,linewidth=.5,alpha=alpha)
        handles.append(Line2D([0],[0],color=color,lw=2,label=name))
    ax.set(xlabel=_AXES[x][1],ylabel=_AXES[y][1],zlabel=_LABELS[output],title=title or '')
    ax.set_xlim(xv[0],xv[-1]); ax.set_ylim(yv[0],yv[-1])
    if len(values): ax.set_zlim(lo,hi)
    ax.view_init(elev=elev,azim=azim); ax.grid(grid)
    if colorbar and len(values): fig.colorbar(ScalarMappable(norm=norm,cmap=cmap),ax=ax,shrink=.65,pad=.12,label=_LABELS[output])
    if legend: ax.legend(handles=handles,loc='upper left')
    return _finish(PlotResult(fig,ax,frame),show,save,export)


def compare(samples, *, x, start, stop, step, models, melt=None, crystal=None, vesicle=None,
            output=None, fixed=None, calibration='warning', on_error='gap', title=None,
            figsize=(8,5), colors=None, styles=None, grid=True, legend=True, log_x=False,
            show=True, save=None, export=None):
    """Compare models of a single phase; optionally hold other phase models fixed.

    Default output: melt viscosity for melt models; relative viscosity for crystal
    or vesicle models. Specify output and the other required models for total viscosity.
    """
    _pyplot(); x=_axis(x); xv=_range(x,start,stop,step)
    if log_x and np.any(xv<=0): raise ValueError('Logarithmic X requires positive values.')
    if isinstance(models,(str,ModelSelection)): raise TypeError('Pass a list of at least two model selectors or names.')
    models=list(models)
    if len(models)<2: raise ValueError('Select at least two models.')
    details=[info(m) for m in models]; group=details[0]['group']
    if any(d['group']!=group for d in details): raise ValueError('Compare models from the same phase group.')
    if {'melt':melt,'crystal':crystal,'vesicle':vesicle}[group] is not None:
        raise ValueError(f'Provide compared {group} models only in models=, not in {group}=.')
    calc=Calculator(calibration,emit_warnings=False); specs=[]; seen=set()
    if output is None: output={'melt':'log10_eta_m','crystal':'eta_r_c','vesicle':'eta_r_b'}[group]
    for model,d in zip(models,details):
        choices={'melt':melt,'crystal':crystal,'vesicle':vesicle}; choices[group]=model
        cfg=_settings(calc,**choices); output=_output(calc,cfg,output)
        if group not in calc._engine.OUTPUT_PHASES[output]: raise ValueError('Compared phase must affect the requested output.')
        params=cfg[group+'_parameters']; signature=(d['name'],json.dumps(params,sort_keys=True))
        if signature in seen: raise ValueError('Duplicate model and parameter combination.')
        seen.add(signature)
        label=d['name']
        if sum(q['name']==d['name'] for q in details)>1:
            label+=' ('+', '.join(f'{k}={v}' for k,v in params.items())+')'
        specs.append((label,cfg))
    fixed=_fixed(fixed,[x]); _check_axes(calc,specs,output,[x])
    frame=_evaluate(calc,_samples(samples),specs,output,x,xv,fixed=fixed,on_error=on_error)
    return _finish(_line(frame,x,output,title=title,figsize=figsize,colors=colors,styles=styles,grid=grid,legend=legend,log_x=log_x),show,save,export)
