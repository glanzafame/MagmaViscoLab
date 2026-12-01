"""Interactive charts from result tables; NaN values are kept as gaps."""
import numpy as np
import plotly.graph_objects as go
from web_core import AXES, OUTPUT_NAMES, HTML_LABELS
COLORS=['#007d9d','#d45a3c','#7956a3','#279165','#c18b16','#4577bd','#c4578b','#686b70','#728835','#905d41']

# Same mesh/legend palette as the Desktop 3D panel.
MESH_COLORS=['#b94a36','#2f6f8f','#d49a2a','#5c8f5a','#7b5ea7','#57616b']

def line_chart(frame,axis,output,*,markers=True,log_x=False,log_y=False,title='',x_title='',y_title='',styles=None):
    subset=frame[frame.output==output]; fig=go.Figure(); col='axis_'+axis
    for i,(name,g) in enumerate(subset.groupby('series',sort=False)):
        custom=styles.get(name,{}) if styles else {}
        fig.add_trace(go.Scatter(x=g[col],y=g.value,mode='lines+markers' if markers else 'lines',name=name,connectgaps=False,line={'color':custom.get('color',COLORS[i%len(COLORS)]),'width':custom.get('width',2),'dash':custom.get('dash','solid')},marker={'size':custom.get('size',5)},customdata=g[['status','warnings','error']].to_numpy(),hovertemplate='%{x:.6g}<br>Value: %{y:.6g}<br>%{customdata[0]}<extra>%{fullData.name}</extra>'))
    fig.update_layout(template='plotly_white',title=title or OUTPUT_NAMES[output],xaxis_title=x_title or AXES[axis][1],yaxis_title=y_title or HTML_LABELS[output],height=540,legend={'orientation':'h','y':-0.22},margin={'l':70,'r':30,'t':70,'b':110},hovermode='closest')
    fig.update_xaxes(type='log' if log_x else 'linear'); fig.update_yaxes(type='log' if log_y else 'linear')
    return fig

def surface_chart(frame,x,y,output,series,*,colorscale='Viridis',title='',reverse=False,
                  show_contours=False,show_colorbar=True,x_title='',y_title='',z_title='',
                  opacities=None,show_mesh=True,mesh_colors=None,show_grid=True):
    """Overlay selected surfaces; one fixed colour scale for all calculated samples.

    The grid is reconstructed from the saved values, including NaN gaps. No
    calculation or interpolation is performed here. A string selects one sample
    for backwards compatibility; an iterable selects multiple samples.
    """
    names=[series] if isinstance(series,str) else list(dict.fromkeys(series))
    subset=frame[frame.output==output]
    all_names=list(subset.series.unique())
    finite=subset.value.to_numpy(dtype=float)
    finite=finite[np.isfinite(finite)]
    lo,hi=(float(finite.min()),float(finite.max())) if finite.size else (0.,1.)
    if lo==hi:
        padding=max(abs(lo)*1e-9,1e-9); lo-=padding; hi+=padding
    fig=go.Figure()
    for name in names:
        f=subset[subset.series==name]
        if f.empty: continue
        xx=f['axis_'+x].unique(); yy=f['axis_'+y].unique()
        z=f.pivot(index='axis_'+y,columns='axis_'+x,values='value').reindex(index=yy,columns=xx).to_numpy(dtype=float)
        opacity=(opacities or {}).get(name,.85)
        fig.add_trace(go.Surface(x=xx,y=yy,z=z,name=name,legendgroup=name,showlegend=False,
            connectgaps=False,coloraxis='coloraxis',opacity=opacity,showscale=False,
            contours={'z':{'show':show_contours,'usecolormap':True,'project':{'z':True}}},
            hovertemplate='X: %{x:.6g}<br>Y: %{y:.6g}<br>Value: %{z:.6g}<extra>%{fullData.name}</extra>'))
        color=(mesh_colors or {}).get(name,MESH_COLORS[all_names.index(name)%len(MESH_COLORS)])
        if show_mesh:
            # Draw a bounded number of grid lines, without bridging invalid points.
            # None separators break each line; NaNs also break individual segments.
            mx,my,mz=[],[],[]
            for j in np.unique(np.linspace(0,len(yy)-1,min(19,len(yy)),dtype=int)):
                mx.extend([*xx,None]); my.extend([*[yy[j]]*len(xx),None]); mz.extend([*z[j,:],None])
            for i in np.unique(np.linspace(0,len(xx)-1,min(19,len(xx)),dtype=int)):
                mx.extend([*[xx[i]]*len(yy),None]); my.extend([*yy,None]); mz.extend([*z[:,i],None])
        else:
            # A legend-only line proxy; no finite geometry is added to the scene.
            mx,my,mz=[None],[None],[None]
        fig.add_trace(go.Scatter3d(x=mx,y=my,z=mz,mode='lines',name=name,legendgroup=name,
            showlegend=True,connectgaps=False,hoverinfo='skip',line={'color':color,'width':2},opacity=.95))
    fig.update_layout(template='plotly_white',title=title or OUTPUT_NAMES[output],
        coloraxis={'colorscale':colorscale,'reversescale':reverse,'cmin':lo,'cmax':hi,'showscale':show_colorbar,
                   'colorbar':{'title':z_title or HTML_LABELS[output],'len':.59,'thickness':17,'x':.90,'y':.69}},
        scene={'xaxis':{'title':x_title or AXES[x][1],'showgrid':show_grid},
               'yaxis':{'title':y_title or AXES[y][1],'showgrid':show_grid},
               'zaxis':{'title':z_title or HTML_LABELS[output],'showgrid':show_grid},
               'aspectmode':'cube','domain':{'x':[0,.80],'y':[0,1]}},height=690,margin={'l':10,'r':140,'t':60,'b':50},
        legend={'orientation':'v','y':.35,'yanchor':'top','x':.82,'xanchor':'left','groupclick':'togglegroup','bgcolor':'white','bordercolor':'#cbd4dc','borderwidth':1},
        uirevision='mvl-surface')
    return fig
