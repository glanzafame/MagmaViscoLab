"""Author-workbook comparison. Recalculate original XLSX formula cells with a
small arithmetic evaluator (not Excel). GRD legacy XLS: read cached values and
recalculate its VFT temperature series at the saved composition. No model
coefficients are copied from MVL for the reference outputs.
"""
import argparse,csv,math,sys,json,re,zipfile,xml.etree.ElementTree as ET,hashlib
from pathlib import Path
from itertools import product
from equation_benchmark import sample,PER,BAS
from grd_biff import read_grd
NS={'s':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
class Workbook:
    def __init__(self,path):
        self.path=path
        with zipfile.ZipFile(path) as z:
            self.sheet=ET.fromstring(z.read('xl/workbook.xml')).find('s:sheets',NS)[0].get('name')
            self.cells={};self.formulas={}
            for c in ET.fromstring(z.read('xl/worksheets/sheet1.xml')).findall('.//s:c',NS):
                a=c.get('r');v=c.find('s:v',NS);f=c.find('s:f',NS)
                if v is not None and c.get('t') not in ('s','str','e','b'):
                    try:self.cells[a]=float(v.text)
                    except (ValueError,TypeError):pass
                if f is not None and f.text:self.formulas[a]=f.text
    def calc(self,addr,inputs):
        cache=dict(inputs)
        def get(a):
            if a in cache:return cache[a]
            if a not in self.formulas:return self.cells[a]
            f=self.formulas[a].replace('$','').replace('^','**')
            f=re.sub(r"'[^']+'!",'',f)
            f=re.sub(r'\b([A-Z]{1,3}[0-9]+)\b',lambda m:f'({get(m[1])!r})',f)
            f=f.replace('EXP','exp')
            if not re.fullmatch(r'[0-9.eE+\-*/() exp]+',f):raise ValueError(f'Unsupported formula {a}: {f}')
            cache[a]=eval(f,{'__builtins__':{},'exp':math.exp});return cache[a]
        return get(addr)

def run(files,out):
    from magmaviscolab.core.viscosity_engine import ViscosityEngine
    e=ViscosityEngine();rows=[];checks=[]
    def record(model,case,book,s,ref,inp,method,cell,coordinate=None):
        settings={'melt_model':model,'calibration_policy':'warning'}
        v=e.calculate_outputs(s,settings,'log10_eta_m'); y=v['log10_eta_m']; err=y-ref
        rows.append(dict(model=model,case=case,workbook=book,reference_cell=cell,reference_method=method,T_C=s.temperature,H2O_wt_percent=s.H2O,reference_inputs=json.dumps(inp,sort_keys=True),MVL_inputs=json.dumps(vars(s),sort_keys=True),coordinate=coordinate,reference_log10_eta=ref,MVL_log10_eta=y,signed_error=err,absolute_error=abs(err),calibration_status=v['calibration']['status'],calibration_warnings='; '.join(v['calibration']['warnings']),within_1e_9=abs(err)<=1e-9))
    def validate(w,cell):
        cached=w.cells[cell];v=w.calc(cell,{});checks.append((w.path.name,cell,cached,v,abs(v-cached)))
        assert math.isclose(v,cached,rel_tol=0,abs_tol=1e-10),(w.path,cell,v,cached)
    common=[('Valdivia et al. (2023)','Valdivia23.xlsx','C17',10,[850,1000,1150,1300]),('Fanesi et al. (2025)','Fanesi 2025.xlsx','C16',5,[750,900,1050,1200]),('Dominijanni et al. (2026)','Dominijanni-et-al.-2026-EPSL-viscosity-calculator.xlsx','C16',5.18,[750,900,1050,1200])]
    for model,fn,cell,maxw,ts in common:
        w=Workbook(files/fn);validate(w,cell)
        cases=[('saved',w.cells['C4'],w.cells['C7'])]+[(f'grid{i+1:02}',t,h) for i,(t,h) in enumerate(product(ts,[maxw*j/4 for j in range(5)]))]
        for case,t,h in cases:
            inp={'C4':t,'C7':h};s=sample(case,t,h,**BAS)
            record(model,case,fn,s,w.calc(cell,inp),inp,'original XLSX cell formulas',cell)
    model='Di Genova et al. (2023)';fn='Digenova23.xlsx';w=Workbook(files/fn);validate(w,'C12')
    masses={'SiO2':60.0843,'TiO2':79.8660,'Al2O3':101.9613,'FeO':71.8440,'MnO':70.9374,'MgO':40.3044,'CaO':56.0774,'Na2O':61.9789,'K2O':94.1960,'P2O5':141.9445,'F2O_1':21.9974}
    dry={k:100*PER.get(k,0)/sum(PER.values()) for k in masses};n=sum(dry[k]/masses[k] for k in masses)
    cases=[('saved',w.cells['C4'],w.cells['C6'])]+[(f'grid{i+1:02}',t,h) for i,(t,h) in enumerate(product([1000,1200,1400,1600],[0,3,6,9,12]))]
    for case,t,x in cases:
        # Independently construct a 100 wt% composition at specified mol% H2O.
        z=18.01528*n*x/(100-x); h=100*z/(100+z);ox={k:v*(100-h)/100 for k,v in dry.items()};s=sample(case,t-273.15,h,**ox);inp={'C4':t,'C6':x}
        record(model,case,fn,s,w.calc('C12',inp),inp,'original XLSX cell formulas; equivalent synthetic peridotite','C12',x)
    model='Valdivia et al. (2025)';fn='Valdivia25.xlsx';w=Workbook(files/fn);validate(w,'C10')
    keys=['SiO2','TiO2','Al2O3','FeO','MnO','MgO','CaO','Na2O','K2O','P2O5']
    cases=[('saved',w.cells['C3'],w.cells['C2'])]+[(f'grid{i+1:02}',t,x) for i,(t,x) in enumerate(product([750,900,1050,1200],[0,25,50,75,100]))]
    for case,t,x in cases:
        inp={'C3':t,'C2':x};ox={k:w.cells[f'C{j}']*x/100+w.cells[f'E{j}']*(1-x/100) for j,k in enumerate(keys,59)}
        s=sample(case,t,0,**ox)
        record(model,case,fn,s,w.calc('C10',inp),inp,'original XLSX formulas; original AND endmember interpolation','C10',x)
    model='Stopponi et al. (2026)';fn='Stopponi-et-al.-2026-Chem.-Geo.-viscosity-calculator.xlsx';w=Workbook(files/fn);validate(w,'B14')
    cases=[('saved',w.cells['B3'],w.cells['B6'],w.cells['B7'],w.cells['B8'])]+[(f'grid{i+1:02}',t,7.01,x+7.01-2.4,2.4) for i,(t,x) in enumerate(product([700,850,1000,1150],[-.15,0,5,10,17.93]))]
    mm={'SiO2':60.0843,'Al2O3':101.9613,'Na2O':61.9789,'K2O':94.1960}
    for case,t,al,na,k in cases:
        inp={'B3':t,'B6':al,'B7':na,'B8':k};mol={'Al2O3':al,'Na2O':na,'K2O':k,'SiO2':100-al-na-k};tot=sum(mol[o]*mm[o] for o in mm);ox={o:100*mol[o]*mm[o]/tot for o in mm};s=sample(case,t,0,**ox)
        record(model,case,fn,s,w.calc('B14',inp),inp,'original XLSX formulas; equivalent four-oxide composition','B14',na+k-al)
    model='Giordano et al. (2008)';fn='Giordano2008.xls';c=read_grd(files/fn);keys=['SiO2','TiO2','Al2O3','FeO','MnO','MgO','CaO','Na2O','K2O','P2O5','H2O','F2O_1'];ox={k:c[f'C{i}'] for i,k in enumerate(keys,7)};h=ox.pop('H2O');a,b,cc=c['B24'],c['B25'],c['B26']
    # The original XLS has six saved temperature-series output cells. Validate the
    # VFT expression against all six before evaluating further temperatures.
    for i in range(24,30):
        t=c[f'E{i}'];ref=c[f'G{i}'];recalc=a+b/(t+273.15-cc);checks.append((fn,f'G{i}',ref,recalc,abs(ref-recalc)));assert abs(ref-recalc)<1e-10
        record(model,f'saved{i-23}',fn,sample(f'saved{i-23}',t,h,**ox),ref,{'A':a,'B':b,'C':cc,'T_C':t},'original XLS cached output',f'G{i}')
    for i,t in enumerate(range(750,1401,50)):
        ref=a+b/(t+273.15-cc);record(model,f'grid{i+1:02}',fn,sample(f'grid{i+1:02}',t,h,**ox),ref,{'A':a,'B':b,'C':cc,'T_C':t},'original XLS cached A,B,C; VFT temperature evaluation','B24:B26')
    def write(path,rs):
        with path.open('w',newline='',encoding='utf-8-sig') as f:
            wr=csv.DictWriter(f,fieldnames=list(rs[0]));wr.writeheader();wr.writerows(rs)
    out.mkdir(parents=True,exist_ok=True);write(out/'author_calculator_results.csv',rows)
    summaries=[]
    for model in dict.fromkeys(r['model'] for r in rows):
        rr=[r for r in rows if r['model']==model];err=[r['signed_error'] for r in rr];y=[r['reference_log10_eta'] for r in rr];x=[r['MVL_log10_eta'] for r in rr];mean=sum(y)/len(y);den=sum((v-mean)**2 for v in y)
        summaries.append(dict(model=model,n=len(rr),max_abs_error=max(map(abs,err)),MAE=sum(map(abs,err))/len(err),RMSE=math.sqrt(sum(v*v for v in err)/len(err)),R2_identity=1-sum(v*v for v in err)/den,within_1e_9=sum(r['within_1e_9'] for r in rr),outside_calibration=sum(r['calibration_status']=='outside_calibration' for r in rr)))
    write(out/'author_calculator_summary.csv',summaries);write(out/'cached_cell_checks.csv',[dict(workbook=a,cell=b,cached=c,recalculated=d,absolute_error=e) for a,b,c,d,e in checks]);
    with (out/'workbook_sha256.txt').open('w') as f:
        for fn in dict.fromkeys(r['workbook'] for r in rows):f.write(f'{hashlib.sha256((files/fn).read_bytes()).hexdigest()}  {fn}\n')
    for r in summaries:print(r)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--files',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();run(a.files.resolve(),a.out.resolve())
