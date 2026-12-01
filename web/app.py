"""MagmaViscoLab 1.1 — Streamlit interface, independent of the scientific engine."""
from pathlib import Path
from copy import deepcopy
import base64
import re
import pandas as pd
import streamlit as st
import streamlit.components.v1 as components
from PIL import Image
import magmaviscolab as mvl
import web_core as core
from charts import line_chart, surface_chart, COLORS, MESH_COLORS

ROOT=Path(__file__).resolve().parent
ASSETS=ROOT/'assets'
st.set_page_config(page_title='MagmaViscoLab 1.1',page_icon=Image.open(ASSETS/'MVL_favicon.png'),layout='wide',initial_sidebar_state='expanded')
if mvl.__version__!='1.1': st.error('This interface requires the supplied MagmaViscoLab 1.1 wheel.'); st.stop()
if 'samples' not in st.session_state: st.session_state.samples=core.sample_frame(mvl.example())
if 'revision' not in st.session_state: st.session_state.revision=0
if 'page' not in st.session_state: st.session_state.page='Calculator'
# Preserve widget values even when model controls are hidden on the Guide page.
for _k in list(st.session_state.keys()):
    if _k.startswith('global_') or _k=='policy':
        st.session_state[_k]=st.session_state[_k]
st.markdown("""<style>
.block-container {padding-top: 2.5rem; padding-bottom: 2rem; max-width: 1500px;}
[data-testid="stSidebar"] .block-container {padding-top: 1.2rem;}
[data-testid="stSidebar"] [data-testid="stVerticalBlock"] {gap: .65rem;}
[data-testid="stSidebar"] button {text-align:left; justify-content:flex-start;}
</style>""",unsafe_allow_html=True)
OXIDE_LABELS=core.OXIDE_LABELS
RESULT_LABELS=core.RESULT_LABELS
HTML_LABELS=core.HTML_LABELS

def navigate(page):
    st.session_state.page=page

def sample_display(frame):
    return frame.rename(columns={**OXIDE_LABELS,'Temperature':'Temperature (°C)','Crystals':'Crystals (vol%)','Vesicles':'Vesicles (vol%)'})


def save_samples(frame):
    st.session_state.samples=core.sample_frame(core.parse_frame(frame)); st.session_state.revision+=1
    for k in ('calc_result','sweep2_result','sweep3_result','compare_result'): st.session_state.pop(k,None)

@st.cache_data(show_spinner=False, max_entries=4, ttl=600)
def export_payloads(frame):
    return core.csv_bytes(frame), core.excel_bytes(frame)

def download(frame,stem,key,kind='results'):
    # Direct downloads, with bounded caching of identical result snapshots.
    # Prepare and download are not separate user actions.
    st.markdown(f'**Download {kind}**')
    a,b=st.columns(2)
    csv_data,xlsx_data=export_payloads(frame)
    a.download_button(f'Download {kind} (CSV)',csv_data,stem+'.csv','text/csv',key=key+'_csv',use_container_width=True)
    b.download_button(f'Download {kind} (XLSX)',xlsx_data,stem+'.xlsx','application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',key=key+'_xlsx_download',use_container_width=True)


def model_editor(group,prefix,default=None,alias=None):
    options=core.aliases(group); alias=alias or st.selectbox(group.capitalize()+' model',options,index=options.index(default or core.defaults()[group]['alias']),format_func=lambda a:core.info(a)['name'],key=prefix+'_model')
    d=core.info(alias); st.caption(core.scientific_text(d['equations']+' · '+d['field_of_application']),unsafe_allow_html=True)
    params={}
    for k,p in d['parameters'].items():
        symbol=p.get('label',k)
        if alias=='Mueller2011' and k=='rp': symbol='rₚ'
        label=f"{symbol} — {p['description']}"; key=prefix+'_'+alias+'_'+k
        if p.get('options'): params[k]=st.selectbox(label,p['options'],index=p['options'].index(p['default']),key=key)
        else: params[k]=st.number_input(label,value=float(p['default']),format='%.10g',key=key,help=p['unit'])
    if st.checkbox('Show calibration checks / symbols',key=prefix+'_'+alias+'_details'):
        st.markdown(core.scientific_text(d['symbols']),unsafe_allow_html=True)
        st.markdown(core.scientific_text(d['field_of_application']),unsafe_allow_html=True)
        # Preserve the registry's original list of implemented checks and notes.
        detail=str(d).partition('Implemented calibration checks:')[2]
        if detail: st.markdown(core.scientific_text('Implemented calibration checks:'+detail).replace('\n','<br>'),unsafe_allow_html=True)
    try: return core.choice(alias,**params)
    except (ValueError,TypeError,OverflowError) as e:
        st.error(str(e)); st.stop()

page=st.session_state.page
with st.sidebar:
    a,b=st.columns([1,2.7],vertical_alignment='center')
    a.image(str(ASSETS/'Logo.png'),width=58)
    b.markdown('**MagmaViscoLab**')
    b.caption('Version 1.1 · Web')
    st.caption('WORKSPACE')
    for i,name in enumerate(['Data','Calculator','2D Plot','3D Plot','Compare models','User Guide']):
        st.button(name,key='nav_'+str(i),type='primary' if page==name else 'secondary',
                  use_container_width=True,on_click=navigate,args=(name,))
    settings={}; policy=st.session_state.get('policy','warning')
    if page!='User Guide':
        st.divider(); st.subheader('Models & parameters')
        for group in core.GROUPS:
            with st.expander(group.capitalize(),expanded=group=='melt'):
                settings[group]=model_editor(group,'global_'+group)
        policy=st.selectbox('Calibration policy',['warning','strict','ignore'],format_func=str.capitalize,key='policy',help='Strict blocks implemented calibration violations; Warning reports them; Ignore skips calibration checks. Mandatory mathematical constraints always apply.')
        st.caption('Checks do not establish complete experimental applicability. Select a scientifically appropriate model.')

st.title(page if page!='Calculator' else 'Magma viscosity calculator')
st.caption('MagmaViscoLab 1.1 · 10 melt models / 8 crystal corrections / 4 vesicle corrections')
samples=core.parse_frame(st.session_state.samples)
by_name={s.name:s for s in samples}

@st.cache_data(show_spinner=False)
def template(suffix): return core.template_bytes(suffix)

def data_page():
    st.markdown('Edit the chemical composition (wt%), temperature (°C), crystals and vesicles (vol%). **Apply changes** before calculating. Missing oxides are zero; no automatic normalization.')
    with st.expander('Import / input template',expanded=True):
        a,b=st.columns(2)
        for c,suffix in [(a,'.xlsx'),(b,'.csv')]:
            c.download_button('Download input template ('+suffix[1:].upper()+')',template(suffix),'MVL_input'+suffix,key='template'+suffix,use_container_width=True)
        uploaded=st.file_uploader('Open Excel or CSV',type=['xlsx','csv'],key='input_upload')
        a,b,_=st.columns([1,1,4])
        if a.button('Load uploaded file',disabled=uploaded is None):
            try: save_samples(core.import_samples(uploaded.getvalue(),uploaded.name)); st.rerun()
            except Exception as e: st.error(str(e))
        if b.button('Restore example samples'):
            save_samples(core.sample_frame(mvl.example())); st.rerun()
    config={'Sample':st.column_config.TextColumn(required=True),'Temperature':st.column_config.NumberColumn('Temperature (°C)',format='%.3f',min_value=0,max_value=2000,required=True),'Crystals':st.column_config.NumberColumn('Crystals (vol%)',format='%.3f',min_value=0,max_value=100),'Vesicles':st.column_config.NumberColumn('Vesicles (vol%)',format='%.3f',min_value=0,max_value=100)}
    for k in mvl.OXIDES: config[k]=st.column_config.NumberColumn(OXIDE_LABELS[k],format='%.3f',min_value=0,max_value=20 if k=='H2O' else None)
    with st.form('data_editor_form'):
        edit=st.data_editor(st.session_state.samples,num_rows='dynamic',key='editor_'+str(st.session_state.revision),column_config=config,hide_index=True,use_container_width=True)
        submit=st.form_submit_button('Apply changes',type='primary')
    if submit:
        try: save_samples(edit); st.rerun()
        except Exception as e: st.error(str(e))
    selected=st.multiselect('Normalize selected samples to 100 wt% (including H₂O)',list(by_name),key='normalize_names_'+str(st.session_state.revision))
    if st.button('Normalize',disabled=not selected):
        try:
            norm={s.name:s for s in core.normalize([by_name[n] for n in selected])}
            save_samples(core.sample_frame([norm.get(s.name,s) for s in samples])); st.rerun()
        except Exception as e: st.error(str(e))
    st.subheader('Validation of saved inputs'); st.dataframe(core.validation(samples),hide_index=True,use_container_width=True)
    st.caption('The oxide-total advisory (±0.5 wt%) is a web display aid, not a model calibration test. Phase-specific mathematical checks are applied by the engine.')
    download(st.session_state.samples,'MVL_samples_r'+str(st.session_state.revision),'data_export',kind='samples')

def selected_samples(prefix,one=False):
    if one: return [by_name[st.selectbox('Sample',list(by_name),key=prefix+'_sample_'+str(st.session_state.revision))]]
    names=st.multiselect('Samples',list(by_name),default=[samples[0].name],key=prefix+'_samples_'+str(st.session_state.revision))
    return [by_name[n] for n in names if n in by_name]

def fixed_model_control(prefix,output=None):
    fixed=core.info(settings['melt']['alias']).get('fixed_melt_physical_parameters') or {}
    if fixed and (output is None or 'melt' in core.PHASES[output]):
        st.info('The selected melt model requires: '+', '.join(f'{k} = {v:g}' for k,v in fixed.items())+'. The original samples will not be edited.')
        return st.checkbox('Apply required fixed values to calculation copies',value=True,key=prefix+'_fixed_model')
    return False

def save_run(key,frame,**meta):
    import uuid
    st.session_state[key]={'frame':frame,'id':uuid.uuid4().hex[:10],**meta}

def show_diagnostics(frame,key):
    failed=frame[frame.error!='']; flagged=frame[frame.warnings!='']
    st.caption(f'{int(frame.value.notna().sum())} finite results · {len(failed)} blocked / invalid · {len(flagged)} with warnings')
    if len(failed): st.error('Some evaluations were blocked or invalid. Missing values are not replaced or interpolated.')
    if len(flagged): st.warning('Some evaluations lie outside implemented calibration checks.')
    if (frame.status=='not_assessed').any(): st.caption('Not assessed means at least one required phase has no complete implemented check; it does not certify applicability.')
    cols=[c for c in ['Sample','series','output',*filter(lambda c:c.startswith('axis_'),frame.columns),'status','warnings','error','fixed_input_overrides'] if c in frame]
    with st.expander('Evaluation diagnostics',expanded=bool(len(failed))): st.dataframe(core.display_results(frame[cols]),hide_index=True,use_container_width=True)

def show_results(key):
    result=st.session_state.get(key)
    if result is None: return
    f=result['frame']; st.caption('Saved calculation snapshot · policy: '+str(f.calibration_policy.iloc[0])+'. Recalculate after changing inputs or models.')
    wide=f.pivot(index='Sample',columns='output',values='value').reindex(index=f.Sample.unique(),columns=list(core.OUTPUTS)).reset_index()
    if len(wide)==1:
        st.subheader('Viscosity results — '+str(wide.Sample.iloc[0]))
        st.caption('log₁₀ η (Pa s) · logarithmic values are dimensionless; Pa s is the reference viscosity unit.')
        for col,k,label,color in zip(st.columns(4),list(core.OUTPUTS)[:4],['Melt','Melt + crystals','Melt + vesicles','Effective viscosity'],['#64748b','#a78018','#327ba5','#a63b2a']):
            v=wide[k].iloc[0]; value=f'{v:.5f}' if pd.notna(v) else '—'
            col.markdown(f'<div style="border:1px solid #dce1e5;border-top:4px solid {color};border-radius:7px;padding:12px;min-height:100px"><b>{label}</b><br><small>{HTML_LABELS[k]}</small><br><span style="font-size:1.65rem;font-weight:600;color:{color}">{value}</span></div>',unsafe_allow_html=True)
        a,b=st.columns(2)
        for col,k,label in [(a,'eta_r_c','Crystal relative viscosity'),(b,'eta_r_b','Vesicle relative viscosity')]:
            v=wide[k].iloc[0]; col.markdown(f'{label} — {HTML_LABELS[k]}',unsafe_allow_html=True); col.metric(label,f'{v:.5f}' if pd.notna(v) else '—',label_visibility='collapsed')
    st.dataframe(core.display_results(wide),hide_index=True,use_container_width=True)
    show_diagnostics(f,key); download(f,'MVL_calculation_'+result['id'],key+'_export')
    download(wide,'MVL_summary_'+result['id'],key+'_wide',kind='summary')

def execute(key,selected,specs,outputs,**kwargs):
    try:
        if not selected: raise ValueError('Select at least one sample')
        if not specs: raise ValueError('Select at least one model')
        bar=st.progress(0.,text='Evaluating MVL models…')
        try: f=core.run(selected,specs,outputs,policy,progress=lambda n:bar.progress(n,text='Evaluating MVL models…'),**kwargs)
        finally: bar.empty()
        save_run(key,f,selected=deepcopy(selected),specs=deepcopy(specs),outputs=tuple(outputs),policy=policy,**deepcopy(kwargs))
    except Exception as e: st.error(str(e))

def calculator_page():
    selected=selected_samples('calc',one=True); sample=selected[0]
    st.dataframe(sample_display(core.sample_frame(selected)),hide_index=True,use_container_width=True)
    force=fixed_model_control('calc')
    computed=core.computed_fields(sample,settings,force)
    if computed:
        with st.expander('Computed model parameters'): st.dataframe(pd.DataFrame(computed),hide_index=True)
    a,b,_=st.columns([1,1,4])
    if a.button('Calculate',type='primary',key='calculate'): execute('calc_result',selected,[('',settings)],list(core.OUTPUTS),force_fixed=force)
    if b.button('Calculate all',key='calculate_all'): execute('calc_result',samples,[('',settings)],list(core.OUTPUTS),force_fixed=force)
    show_results('calc_result')

def range_widget(axis,prefix,max_points):
    start,end,step=core.AXES[axis][2]
    a,b,c=st.columns(3)
    start=a.number_input('From',value=start,format='%.9g',key=prefix+'_'+axis+'_from')
    end=b.number_input('To',value=end,format='%.9g',key=prefix+'_'+axis+'_to')
    step=c.number_input('Step',value=step,format='%.9g',key=prefix+'_'+axis+'_step')
    return core.range_values(axis,start,end,step,max_points)

def fixed_controls(prefix,axes,selected,output,specs,comparison=False):
    choices=core.available_axes([s for _,s in specs],output,comparison=comparison)
    possible=[a for a in choices if a not in axes]
    fixed={}
    with st.expander('Fixed physical parameters (optional)'):
        st.caption('If not overridden, each sample retains its original value and each model retains its chosen strain rate.')
        for a in possible:
            if st.checkbox('Override '+a,key=prefix+'_override_'+a):
                attr=core.AXES[a][0]; default=getattr(selected[0],attr) if selected and attr else .1
                lo,hi=core.PARAMETER_LIMITS[a]; fixed[a]=st.number_input(core.AXES[a][1],min_value=lo,max_value=hi,value=float(default),format='%.9g',key=prefix+'_fixed_'+a)
    return fixed

def graph_export(fig,key):
    st.plotly_chart(fig,use_container_width=True,key=key,config={'displaylogo':False,'toImageButtonOptions':{'format':'png','filename':'MVL_plot','scale':3}})
    st.download_button('Download interactive HTML',fig.to_html(full_html=True,include_plotlyjs=True).encode(),'MVL_plot.html','text/html',key=key+'_html')
    st.caption('Use the camera icon in the chart toolbar to download PNG.')

def plot_result(key):
    r=st.session_state.get(key)
    if r is None:return
    f=r['frame']; x=r['x'][0]; y=r.get('y'); output=st.selectbox('Displayed result',r['outputs'],format_func=core.OUTPUTS.get,key=key+'_view_'+r['id'])
    st.caption('Saved plot snapshot · '+r['policy']+' · recalculate after changing inputs or models.')
    series=list(f.series.unique()); shown=f
    keep=st.multiselect('Visible surfaces' if y else 'Visible curves',series,default=series,key=key+'_visible_'+r['id']); shown=f[f.series.isin(keep)]
    with st.expander('Plot appearance'):
        a,b,c=st.columns(3); title=a.text_input('Title',key=key+'_title'); xt=b.text_input('X axis label (optional)',key=key+'_xt'); yt=c.text_input('Y axis label (optional)',key=key+'_yt')
        if y:
            a,b=st.columns(2); zt=a.text_input('Z axis label (optional)',key=key+'_zt'); colors=b.selectbox('Color scale',['Viridis','Plasma','Cividis','Turbo','RdBu'],key=key+'_colors')
            a,b,c=st.columns(3); reverse=a.checkbox('Reverse color scale',key=key+'_reverse'); contours=b.checkbox('Show Z contours',key=key+'_contours'); colorbar=c.checkbox('Shared colorbar',value=True,key=key+'_colorbar')
            a,b=st.columns(2); mesh=a.checkbox('Show surface mesh',value=True,key=key+'_mesh'); grid=b.checkbox('Show axis grid',value=True,key=key+'_grid')
            opacities={}; mesh_colors={}
            for i,name in enumerate(series):
                a,b=st.columns([3,1]); opacities[name]=a.slider('Opacity — '+name,.1,1.,.85,.05,key=key+'_opacity_'+r['id']+'_'+str(i))
                mesh_colors[name]=b.color_picker('Mesh / legend — '+name,MESH_COLORS[i%len(MESH_COLORS)],key=key+'_meshcolor_'+r['id']+'_'+str(i))
            st.caption('Mesh and legend colours identify samples. The surface colour represents viscosity. The shared colour scale spans all finite values in the saved calculation for this output, including hidden surfaces.')
        else:
            markers=st.checkbox('Markers',value=True,key=key+'_markers'); logx=st.checkbox('Logarithmic X axis',key=key+'_logx',disabled=(shown['axis_'+x]<=0).any()); logy=st.checkbox('Logarithmic Y axis (relative factors only)',key=key+'_logy',disabled=output.startswith('log10') or (shown.value.dropna()<=0).any())
            styles={}
            for i,s in enumerate(series):
                if st.checkbox('Customize '+s,key=key+'_style_'+str(i)):
                    a,b,c=st.columns(3); styles[s]={'color':a.color_picker('Color',COLORS[i%len(COLORS)],key=key+'_color_'+str(i)),'width':b.slider('Line width',1,6,2,key=key+'_width_'+str(i)),'dash':c.selectbox('Line style',['solid','dash','dot','dashdot'],key=key+'_dash_'+str(i))}
    if y:
        fig=surface_chart(f,x,y[0],output,keep,colorscale=colors,title=title,reverse=reverse,show_contours=contours,show_colorbar=colorbar,x_title=xt,y_title=yt,z_title=zt,opacities=opacities,show_mesh=mesh,mesh_colors=mesh_colors,show_grid=grid)
    else: fig=line_chart(shown,x,output,markers=markers,log_x=logx and not (shown['axis_'+x]<=0).any(),log_y=logy and not output.startswith('log10') and not (shown.value.dropna()<=0).any(),title=title,x_title=xt,y_title=yt,styles=styles)
    if keep: graph_export(fig,key+'_chart')
    else: st.info('Select at least one curve or surface to display the chart.')
    show_diagnostics(f,key); download(f,'MVL_plot_'+r['id'],key+'_export')
    with st.expander('Query a point (exact engine calculation, not interpolation)'):
        xx=st.number_input(core.AXES[x][1],value=float(r['x'][1][0]),format='%.9g',key=key+'_query_x_'+r['id']); cond={**(r.get('fixed') or {}),x:xx}
        if y: cond[y[0]]=st.number_input(core.AXES[y[0]][1],value=float(y[1][0]),format='%.9g',key=key+'_query_y_'+r['id'])
        if st.button('Evaluate point',key=key+'_query'):
            try: st.dataframe(core.display_results(core.run(r['selected'],r['specs'],[output],r['policy'],fixed=cond,force_fixed=r.get('force_fixed',False))[['series','value','status','warnings','error']]).rename(columns={'Value':RESULT_LABELS[output]}),hide_index=True,use_container_width=True)
            except Exception as e: st.error(str(e))

def sweep_page(dim):
    prefix='sweep'+str(dim); key=prefix+'_result'; a,b=st.columns(2)
    with a: selected=selected_samples(prefix)
    output=b.selectbox('Output',list(core.OUTPUTS),index=3,format_func=core.OUTPUTS.get,key=prefix+'_output')
    force=fixed_model_control(prefix,output); specs=[('',settings)]
    axes=core.available_axes([settings],output)
    if len(axes)<dim-1: st.warning('This output has too few independent variables for the selected plot.'); plot_result(key); return
    a,b=st.columns(2); x=a.selectbox('X variable',axes,key=prefix+'_x')
    y=b.selectbox('Y variable',[a for a in axes if a!=x],key=prefix+'_y') if dim==3 else None
    try:
        st.caption('X range · '+core.AXES[x][1]); xv=range_widget(x,prefix+'_x',2000 if dim==3 else core.MAX_POINTS)
        yv=None
        if y:
            st.caption('Y range · '+core.AXES[y][1]); yv=range_widget(y,prefix+'_y',2000)
        if y and (len(xv)<2 or len(yv)<2): raise ValueError('A 3D surface requires at least two points per axis')
        fixed=fixed_controls(prefix,[x,y],selected,output,specs)
        # All outputs can be included for reproducibility; plotted axes still follow selected output.
        all_outputs=st.checkbox('Calculate and export all six outputs',value=False,key=prefix+'_all')
        outputs=[output]+[k for k in core.OUTPUTS if k!=output] if all_outputs else [output]
        count=len(selected)*len(xv)*(len(yv) if y else 1)*len(outputs); st.caption(f'{count:,} output evaluations · maximum {core.MAX_EVALUATIONS:,}')
        if st.button('Calculate plot',type='primary',disabled=not selected or count>core.MAX_EVALUATIONS,key=prefix+'_run'):
            execute(key,selected,specs,outputs,x=(x,xv),y=(y,yv) if y else None,fixed=fixed,force_fixed=force)
    except ValueError as e: st.error(str(e))
    plot_result(key)

def compare_page():
    a,b=st.columns(2)
    with a: selected=selected_samples('compare')
    group=b.radio('Model family',['melt','crystal','vesicle'],horizontal=True,key='compare_group')
    options=core.aliases(group); chosen=st.multiselect('Models to compare',options,default=options[:2],format_func=lambda a:core.info(a)['name'],key='compare_chosen_'+group)
    specs=[]
    for alias in chosen:
        with st.expander(core.info(alias)['name']+' — parameters'):
            new=deepcopy(settings); new[group]=model_editor(group,'cmp_'+alias,alias=alias); specs.append((new[group]['name'],new))
    st.caption('Only the chosen family varies; the other phase models and sample conditions remain identical. Anhydrous models reject nonzero shared H₂O rather than silently changing it.')
    if specs:
        a,b=st.columns(2); output=a.selectbox('Comparison output',core.GROUP_OUTPUTS[group],format_func=core.OUTPUTS.get,key='compare_output_'+group)
        axes=core.available_axes([s for _,s in specs],output,comparison=True)
        x=b.selectbox('X variable',axes,key='compare_x_'+group+'_'+output)
        try:
            xv=range_widget(x,'compare',core.MAX_POINTS)
            fixed=fixed_controls('compare',[x],selected,output,specs,comparison=True)
            count=len(selected)*len(specs)*len(xv); st.caption(f'{count:,} output evaluations · maximum {core.MAX_EVALUATIONS:,}')
            if st.button('Calculate comparison',type='primary',disabled=not selected or count>core.MAX_EVALUATIONS,key='compare_run'):
                execute('compare_result',selected,specs,[output],x=(x,xv),fixed=fixed,force_fixed=False)
        except ValueError as e: st.error(str(e))
    plot_result('compare_result')

def guide_page():
    st.markdown('Web User Guide — instructions for the Streamlit interface, with the original scientific model equations and references.')
    folder=ASSETS/'web_guide'; chapters=sorted(folder.glob('*.html'))
    chapter=st.selectbox('Chapter',chapters,format_func=lambda p:p.stem.replace('_',' ').title())
    text=chapter.read_text(encoding='utf-8'); css=(folder/'style.css').read_text(encoding='utf-8')
    def embed(match):
        p=folder/match.group(1)
        if p.is_file() and p.suffix.lower()=='.png': return 'src="data:image/png;base64,'+base64.b64encode(p.read_bytes()).decode()+'"'
        return match.group(0)
    text=re.sub(r'src="([^"\n]+)"',embed,text)
    text=text.replace('</head>', '<style>'+css+'\n body{margin:20px;font-family:Arial,sans-serif} img{max-width:100%;height:auto} table{max-width:100%}</style></head>')
    st.download_button('Download Web User Guide (PDF)',(ASSETS/'MVL_Web_User_Guide.pdf').read_bytes(),'MVL_Web_User_Guide.pdf','application/pdf')
    components.html(text,height=540 if chapter.name.startswith('01_') else 850,scrolling=True)

{'Data':data_page,'Calculator':calculator_page,'2D Plot':lambda:sweep_page(2),'3D Plot':lambda:sweep_page(3),'Compare models':compare_page,'User Guide':guide_page}[page]()
st.divider(); st.caption('MagmaViscoLab 1.1 · shared rheological engine · all numerical outputs use the original Python package. The web interface is a release candidate.')
