"""MVL 1.1 equation-level verification (not empirical validation).
Run: python benchmark.py --src PATH_TO_MVL_SRC --out results.csv
Requires mpmath. All reference equations are evaluated separately at 50 dps.
Coefficients transcribed from the supplied MVL implementation and equation guide;
this tests numerical implementation, not independent authentication of coefficients.
"""
import argparse, csv, json, math, sys, hashlib
from pathlib import Path
from core.sample import Sample
import mpmath as mp
mp.mp.dps = 50
D=lambda x: mp.mpf(str(x))
M={k:D(v) for k,v in dict(SiO2=60.0843,TiO2=79.8658,Al2O3=101.9613,FeO=71.8444,Fe2O3=159.6882,MnO=70.9374,MgO=40.3044,CaO=56.0774,Na2O=61.9789,K2O=94.1960,P2O5=141.9446,H2O=18.0153,F2O_1=37.996).items()}
OX=list(M)+['Cr2O3']
def sample(name,t,water,**ox):
    return Sample(name=name,temperature=t,crystals=15.,Vesicles=10.,**{k:float(water if k=='H2O' else ox.get(k,0)) for k in OX})
BAS=dict(SiO2=49.5,TiO2=1.8,Al2O3=16.5,FeO=9.2,Fe2O3=2.1,MnO=.2,MgO=7.5,CaO=9.8,Na2O=2.5,K2O=.6,P2O5=.3)
AND=dict(SiO2=58.2,TiO2=.9,Al2O3=17.2,FeO=5.5,Fe2O3=1.8,MnO=.1,MgO=3.2,CaO=6.5,Na2O=3.5,K2O=1.8,P2O5=.3)
RHY=dict(SiO2=73.5,TiO2=.2,Al2O3=13.5,FeO=1.5,Fe2O3=.5,MnO=.05,MgO=.3,CaO=1.2,Na2O=4.1,K2O=4.5,P2O5=.05)
PER=dict(SiO2=45,Al2O3=4,FeO=8,MgO=38,CaO=4,Na2O=.3,K2O=.1,TiO2=.2,MnO=.1)
# Synthetic dry compositions, not claimed to reproduce experimental analyses.
ANDLOW=dict(AND,FeO=3.5,Fe2O3=.8,TiO2=.4,MnO=.08)
HAP=dict(SiO2=75,Al2O3=10,Na2O=10,K2O=5)
def myega(t,tg,m,a=D(-2.93)):
    r=tg/t; q=12-a
    return a+q*r*mp.exp((m/q-1)*(r-1))
def schneider(x,tg,b,c,d):
    z=x/(x+D(b)*(100-x)); return 136*z+D(tg)*(1-z)+(D(tg)-136)*z*(1-z)*(D(c)+D(d)*(1-z))
def melt_ref(name,s):
    t=D(s.temperature)+D(273.15); w=D(s.H2O)
    v={k:D(getattr(s,k)) for k in OX}; f=v['FeO']/M['FeO']; f3=2*v['Fe2O3']/M['Fe2O3']; r=f/(f+f3) if f+f3 else 0
    if name.startswith('Vetere'):
        return D(-4.26)+D(5515.26)/(t-D(275.43))+D(1907.23)/(t-D(626.24))*mp.exp((D(218.66)/r-D(469.1)*w)/t)
    if name.startswith('Shaw'):
        n={k:v[k]/M[k] for k in ('SiO2','TiO2','Al2O3','FeO','MgO','CaO','Na2O','K2O','H2O')}; n['Al2O3']*=2; n['FeO']=f+f3
        total=sum(n.values()); x=n['SiO2']/total
        slope=x/(1-x)*sum(n[k]*D(c)/total for k,c in dict(H2O=2,Na2O=2.8,K2O=2.8,FeO=3.4,MgO=3.4,CaO=4.5,TiO2=4.5,Al2O3=6.7).items())
        return (slope*(10000/t-D(1.5))-D(6.4))/mp.log(10)-1
    if name.startswith(('Hui','Giordano')):
        ks=[k for k in M if k not in ('Fe2O3','F2O_1')]; v['FeO']=(f+f3)*M['FeO']
        if name.startswith('Giordano'):
            ks+=['F2O_1']; scale=(100-w)/sum(v[k] for k in ks if k!='H2O'); n={k:v[k]*(1 if k=='H2O' else scale)/M[k] for k in ks}; factor=100
        else:
            n={k:v[k]/M[k] for k in ks}; factor=1
        x={k:factor*q/sum(n.values()) for k,q in n.items()}
        si,ti,al,fe,mn,mg,ca,na,k,p,h=[x[key] for key in ('SiO2','TiO2','Al2O3','FeO','MnO','MgO','CaO','Na2O','K2O','P2O5','H2O')]
        if name.startswith('Giordano'):
            fl=x['F2O_1']; vol=h+fl
            b=sum(D(co)*term for co,term in zip([159.56,-173.34,72.13,75.69,-38.98,-84.08,141.54,-2.43,-.91,17.62],[si+ti,al,fe+mn+p,mg,ca,na+vol,vol+mp.log1p(h),(si+ti)*(fe+mn+mg),(si+ti+al+p)*(na+k+h),al*(na+k)]))
            c=sum(D(co)*term for co,term in zip([2.75,15.72,8.32,10.2,-12.29,-99.54,.3],[si,al+ti,fe+mn+mg,ca,na+k,mp.log1p(vol),(al+fe+mn+mg+ca-p)*(na+k+vol)]))
            return D(-4.55)+b/(t-c)
        aa=max(al-na-k,0); alk=max(na+k-al,0); pair=2*min(al,na+k); z=h**(1/(1+D(185.797)/t)); fm=fe+mn
        xs=[si,ti,aa,fm,mg,ca,alk,p,h,pair,z]
        coeffs=[[-6.83,-170.79,-14.71,0,-18.01,-19.76,34.31,0,159.26,-8.43,-140.38],[18.14,248.93,32.61,0,25.96,22.64,-68.29,0,-48.55,16.12,38.84],[0,0,21.73,-61.98,-105.53,-69.92,-85.67,0,-432.22,-3.16,332.01],[2.16,-143.05,-22.10,38.56,110.83,67.12,58.01,384.77,513.75,0,-404.97]]
        a,b,c,d=[sum(D(co)*xx for co,xx in zip(row,xs)) for row in coeffs]; return a+1000*b/t+mp.exp(c+1000*d/t)
    if name.startswith('Di Genova'):
        mm=dict(M,TiO2=D(79.8660),FeO=D(71.8440),P2O5=D(141.9445),F2O_1=D(21.9974),H2O=D(18.01528))
        x=100*(w/mm['H2O'])/sum(v[k]/mm[k] for k in mm if k!='Fe2O3')
        return myega(t,schneider(x,993.3,.2737,1.686,-1.779),D(59.069)-D(.6281)*x)
    if name=='Valdivia et al. (2023)':
        x=sum(D(c)*w**i for i,c in enumerate([0,3.552,-.09059,.002282,-5.209e-5,7.635e-7])); return myega(t,schneider(x,940.1,.2351,1.234,-1.47),D(40.7))
    if name.startswith('Fanesi'):
        x=D(-.0854)*w*w+D(3.7366)*w+D(.0105); return myega(t,schneider(x,899.95,.25557,1.1576,-1.34585),D(31.10585)+D(.2709)*x)
    if name.startswith('Dominijanni'):
        x=D(-.0801)*w*w+D(3.6258)*w; return myega(t,schneider(x,917.05,.1322,1.54232,-1.40674),D(35.92)+D(.18857)*x)
    if name=='Valdivia et al. (2025)':
        v['FeO']=(f+f3)*M['FeO']; q=(v['FeO']+v['TiO2']+v['MnO'])/sum(v[k] for k in M if k not in ('Fe2O3','H2O'))
        tm=100*q*D(99.96227272727272)/(D(6.76731707317073)+D(.793663414634147)+D(.17289512195122)-q*(D(99.69246829268295)-D(99.96227272727272)))
        return myega(t,D(737)+D(273.15)-D(.26077)*tm-D(.00569)*tm**2,D(31.8)-D(.013)*tm)
    if name.startswith('Stopponi'):
        n={k:v[k]/M[k] for k in ('SiO2','Al2O3','Na2O','K2O')}; x=100*(n['Na2O']+n['K2O']-n['Al2O3'])/sum(n.values()); return myega(t,1034*(1+x)**D(-.10),D(22.95)+D(.70)*x,D(-1.55)-D(6.35)*D(.55)**x)
    raise KeyError(name)
def correction_ref(name,phi,p):
    x=D(phi)/100; p={k:D(v) if isinstance(v,(int,float)) else v for k,v in p.items()}
    if name.startswith('Roscoe'): return (1-D(1.35)*x)**D(-2.5)
    if name.startswith('Krieger'): return (1-x/p['phi_m'])**(-p['intrinsic_viscosity']*p['phi_m'])
    if name.startswith('Caricchi'):
        l=mp.log10(p['strain_rate']); pm=D(.066499)*mp.tanh(D(.913424)*l+D(3.850623))+D(.591806); d=D(-6.301095)*mp.tanh(D(.818496)*l+D(2.86))+D(7.462405); a=D(-.000378)*mp.tanh(D(1.148101)*l+D(3.92))+D(.999572); g=D(3.987815)*mp.tanh(D(.8908)*l+D(3.24))+D(5.099645); y=x/pm
        return (1+y**d)/(1-a*mp.erf(mp.sqrt(mp.pi)*y*(1+y**g)/(2*a)))**(D(2.5)*pm)
    if name.startswith('Costa'):
        pm=p['phi_star']; g=p['gamma_exponent']; a=1-p['xi']; y=x/pm
        return (1+y**(13-g))/(1-a*mp.erf(mp.sqrt(mp.pi)*y*(1+y**g)/(2*a)))**(D(2.5)*pm)
    if name=='Vona et al. (2011)': return (1-x*(D(.321)*p['rp']+D(3.02))/2)**(-2*(1-p['alpha']*mp.log10(p['gamma'])))
    if name.startswith('Mueller'): return (1-x/(D(.656)*mp.exp(-mp.log10(p['rp'])**2/(2*D(1.08)**2))))**-2
    if name.startswith('Faroughi'): return ((D(.637)-x)/(D(.637)*(1-x)))**(-D(2.5)*D(.637)/(1-D(.637)))
    if name.startswith('Liu'): return p['eta_r_max']**(mp.expm1(-p['k']*x**p['n'])/mp.expm1(-p['k']))
    if name.startswith('Mackenzie'): return 1-5*x/3
    if name.startswith('Pal'): return (1-x/D(.7))**(-3*D(.7) if p['mode'].startswith('low') else 5*D(.7)/3)
    if name.startswith('Mader'): return (1-x)**(-1 if p['mode'].startswith('low') else D(5)/3)
    if name=='Vona et al. (2016)': return 10**(-p['alpha']*(x/(1-x))**p['beta'])
    raise KeyError(name)

def run(src,out):
    sys.path.insert(0,str(src)); from core.viscosity_engine import ViscosityEngine
    e=ViscosityEngine(); rows=[]
    expected_counts={'melt':10,'crystal':8,'vesicle':4}
    for group,count in expected_counts.items():
        names=e.get_model_names(group)
        if len(names)!=count:
            raise RuntimeError(f'Expected {count} {group} models; found {len(names)}: {names}')
        manager=getattr(e,e.MODEL_MANAGERS[group])
        if getattr(manager,'load_errors',{}):
            raise RuntimeError(f'Model loading errors: {manager.load_errors}')
    def record(group,name,case,s,p,expected,fn,quantity,kind='equation',policy='strict'):
        row=dict(group=group,model=name,case=case,test_type=kind,policy=policy,quantity=quantity,inputs=json.dumps(vars(s),sort_keys=True),parameters=json.dumps(p,sort_keys=True),expected=str(expected),actual='',absolute_error='',status='',note='')
        try:
            actual=fn(); row['actual']=str(actual)
            if isinstance(expected,str): passed=actual==expected
            else:
                err=abs(float(actual)-float(expected)); row['absolute_error']=f'{err:.12g}'; passed=math.isclose(float(actual),float(expected),rel_tol=1e-9,abs_tol=1e-9)
            row['status']='PASS' if passed else 'FAIL'
        except Exception as ex: row['status']='ERROR'; row['note']=f'{type(ex).__name__}: {ex}'
        rows.append(row)
    for name in e.get_model_names('melt'):
        for i,(t,w) in enumerate([(1050,0),(1150,1.5),(1350,2.5)]):
            ox=AND if name.startswith(('Vetere','Hui')) else BAS
            if name.startswith('Shaw'): ox=RHY
            if name.startswith('Giordano'): ox=[BAS,AND,RHY][i]
            if name.startswith('Di Genova'): ox=PER; w=[0,1,2][i]
            if name=='Valdivia et al. (2025)': ox=ANDLOW; w=0
            if name.startswith('Stopponi'): ox=HAP; w=0
            s=sample(f'M{i+1}',t,w,**ox); settings={'melt_model':name,'melt_parameters':{}}
            record('melt',name,f'M{i+1}',s,{},float(melt_ref(name,s)),lambda:e.calculate_outputs(s,settings,'log10_eta_m')['log10_eta_m'],'log10_eta_m')
    for group,attr,output in [('crystal','crystals','eta_r_c'),('vesicle','Vesicles','eta_r_b')]:
        manager=getattr(e,e.MODEL_MANAGERS[group])
        for name in e.get_model_names(group):
            model=manager.get_model(name); defaults={k:v['default'] for k,v in model.parameters.items()}
            modes=[defaults]
            if name.startswith(('Pal','Mader')): modes=[dict(defaults,mode=x) for x in model.parameters['mode']['options']]
            for p in modes:
                for i,fraction in enumerate([0,10,20,25] if name=='Vona et al. (2011)' else [0,10,20,35]):
                    q=dict(p)
                    if name=='Vona et al. (2011)': q.update(rp=6.,gamma=[.1,.02,.1,1.][i])
                    if name.startswith('Caricchi'): q['strain_rate']=[1e-5,1e-6,1e-4,.1][i]
                    if name.startswith('Mueller'): q['rp']=[1.,.5,3.,1.][i]
                    if name.startswith('Krieger') and i==3: q.update(phi_m=.65,intrinsic_viscosity=3.)
                    s=sample(f'{group}{i}',1150,0,**BAS); setattr(s,attr,fraction); policy='warning' if name=='Vona et al. (2011)' and fraction==0 else 'strict'
                    settings={group+'_model':name,group+'_parameters':q,'calibration_policy':policy}
                    record(group,name,f'{group}{i}_{q.get("mode", "")}',s,q,float(correction_ref(name,fraction,q)),lambda:e.calculate_outputs(s,settings,output)[output],output,policy=policy)
    # Policy behaviour and hard constraints; no expectation is read from engine output.
    def check_policy(s,settings,out,expected,policy,case):
        settings=dict(settings,calibration_policy=policy); name=next(v for k,v in settings.items() if k.endswith('_model')); group=next(k.split('_')[0] for k in settings if k.endswith('_model'))
        def f():
            try:
                r=e.calculate_outputs(s,settings,out); return 'warning' if r['calibration']['warnings'] else 'accepted'
            except ValueError: return 'rejected'
        record(group,name,case,s,settings,expected,f,out,'policy',policy)
    for name,s in [('Vetere et al. (2008)',sample('hot',1600,2,**AND)),('Hui & Zhang (2007)',sample('cold',290,0,**AND))]:
        for pol,ex in [('strict','rejected'),('warning','warning'),('ignore','accepted')]:check_policy(s,{'melt_model':name},'log10_eta_m',ex,pol,'extrapolation')
    for pol in ['strict','warning','ignore']:
        check_policy(sample('singularity',350,2,**AND),{'melt_model':'Vetere et al. (2008)'},'log10_eta_m','rejected',pol,'hard_temperature')
        s=sample('packing',1150,0,**BAS); s.Vesicles=60; check_policy(s,{'vesicle_model':'Mackenzie (1950)'},'eta_r_b','rejected',pol,'hard_packing')
        s=sample('vona_temperature',1000,0,**BAS); s.crystals=20; check_policy(s,{'crystal_model':'Vona et al. (2011)','crystal_parameters':dict(rp=6.,alpha=.06,gamma=.1)},'eta_r_c','accepted',pol,'temperature_not_checked')
    s=sample('three_phase',1150,1.5,**BAS); s.crystals=20; s.Vesicles=10
    cfg={'melt_model':'Giordano et al. (2008)','crystal_model':'Roscoe (1952)','vesicle_model':'Mader et al. (2013)','melt_parameters':{},'crystal_parameters':{},'vesicle_parameters':{'mode':'low Ca (spherical vesicles)'},'calibration_policy':'strict'}
    a=melt_ref(cfg['melt_model'],s); b=correction_ref(cfg['crystal_model'],20,{}); c=correction_ref(cfg['vesicle_model'],10,cfg['vesicle_parameters'])
    for output,exp in dict(log10_eta_m=a,log10_eta_mc=a+mp.log10(b),log10_eta_mb=a+mp.log10(c),log10_eta_mcb=a+mp.log10(b*c),eta_r_c=b,eta_r_b=c).items():
        record('engine','Three-phase combination',output,s,cfg,float(exp),lambda:e.calculate_outputs(s,cfg)[output],output,'integration')
    out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('w',newline='',encoding='utf-8-sig') as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    from collections import Counter
    print(Counter(r['status'] for r in rows)); print(Counter((r['test_type'],r['status']) for r in rows))
    for r in rows:
        if r['status']!='PASS': print(r['model'],r['case'],r['status'],r['expected'],r['actual'],r['note'])
    return 0 if all(r['status']=='PASS' for r in rows) else 1
if __name__=='__main__':
    ap=argparse.ArgumentParser(); ap.add_argument('--src',type=Path,required=True); ap.add_argument('--out',type=Path,default=Path('results.csv')); args=ap.parse_args(); sys.exit(run(args.src.resolve(),args.out))
