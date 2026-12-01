import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
from pathlib import Path

st.set_page_config(page_title='Who is responsible? Who is vulnerable?', page_icon='⚖️', layout='wide')
DATA = Path(__file__).parent / 'ai_risk_data.csv'
df = pd.read_csv(DATA, keep_default_na=True)
for c in ['responsibility', 'vulnerability', 'gap']:
    df[c] = pd.to_numeric(df[c], errors='coerce')
ACTORS = ['AI Developer (General-purpose)', 'AI Developer (Specialised)', 'AI Deployer', 'AI Infrastructure Provider', 'AI Governance Actor', 'AI User', 'Affected Stakeholder']
RISKS = sorted(df['risk'].unique())
BLUE = '#2563a6'
RED = '#d85b46'

if 'level' not in st.session_state: st.session_state.level = '1 · Ecosystem overview'
if 'actor' not in st.session_state: st.session_state.actor = ACTORS[0]
if 'risk' not in st.session_state: st.session_state.risk = 'Toxic content'

def go_to(level):
    st.session_state.level = level

st.title('Who is responsible? Who is vulnerable?')
st.caption('AI RISK DASHBOARD  ·  EXPERT JUDGMENTS  ·  2025–2030')
st.markdown('''<style>
.block-container {padding-top:2rem; padding-bottom:3rem; max-width:1450px;}
h1 {font-weight:750 !important; letter-spacing:-0.035em;}
h2 {letter-spacing:-0.02em;}
div[data-testid="stMetric"] {background:#f4f7fb; border:1px solid #e0e8f1; border-radius:12px; padding:14px 18px; min-height:105px;}
div[data-testid="stMetric"] * {color:#102b46 !important;}
div.stButton > button[kind="primary"] {border-radius:8px; font-weight:600;}
div[data-testid="stExpander"] {border:1px solid #dbe4ed; border-radius:10px;}
</style>''', unsafe_allow_html=True)
level = st.radio('Explore the dashboard', ['1 · Ecosystem overview', '2 · Actor detail', '3 · Risk comparison'], key='level', horizontal=True)
st.markdown('**Reading the gap:** responsibility − vulnerability. A negative value means the group was rated more vulnerable than responsible; a positive value means the reverse. Ratings are expert medians on a 1–5 scale, not probabilities or measured outcomes.')

if level.startswith('1'):
    st.header('1. The AI ecosystem at a glance')
    st.write('For each actor, the bars count risks where vulnerability is rated higher, responsibility is rated higher, or both ratings are equal. AI users and affected stakeholders are frequently rated more vulnerable; choose an actor to see the individual ratings.')
    a,b,c=st.columns(3)
    a.metric('Actor groups',f'{df.actor.nunique()}')
    b.metric('Risk categories',f'{df.risk.nunique()}')
    c.metric('Largest negative gap','−4')
    st.caption('Largest negative gap: affected stakeholders and toxic content (responsibility 1, vulnerability 5).')
    overview=df.dropna(subset=['gap']).copy()
    overview['Comparison']=overview['gap'].map(lambda v: 'Vulnerability higher' if v < 0 else ('Responsibility higher' if v > 0 else 'Equal ratings'))
    counts=(overview.groupby(['actor','Comparison']).size().rename('Number of risks').reset_index())
    fig=px.bar(counts,x='Number of risks',y='actor',color='Comparison',orientation='h',barmode='stack',text='Number of risks',
        color_discrete_map={'Vulnerability higher':'#c64d3b','Equal ratings':'#718096','Responsibility higher':'#2869a6'},
        category_orders={'actor':ACTORS,'Comparison':['Vulnerability higher','Equal ratings','Responsibility higher']})
    fig.update_traces(texttemplate='%{text}', textposition='inside', insidetextanchor='middle', hovertemplate='%{y}<br>%{fullData.name}: %{x} risks<extra></extra>')
    fig.update_layout(height=440,xaxis={'title':'Number of risk categories','range':[0,24],'dtick':4},yaxis={'title':'','autorange':'reversed'},legend={'title':'Comparing the two ratings','orientation':'h','y':1.12},margin={'l':10,'r':20,'t':25,'b':20})
    st.plotly_chart(fig, width='stretch')
    st.caption('Counts are based on 24 risk categories per actor, except affected stakeholders (23 rated; competitive dynamics is missing). Equal ratings mean the gap is zero, not that the risk is absent.')
    st.selectbox('Choose an actor to investigate',ACTORS,key='actor')
    st.button('Explore this actor →', type='primary', on_click=go_to, args=('2 · Actor detail',))

elif level.startswith('2'):
    st.header('2. Explore one actor across risks')
    st.write('Choose an actor to compare its responsibility and vulnerability ratings for each risk. Each pair of bars shows the expert medians on the same 1–5 scale; equal-length bars mean the two ratings are equal.')
    actor=st.selectbox('Actor group',ACTORS,key='actor')
    a=df[df.actor==actor].copy().sort_values(['gap','risk'],na_position='last')
    valid=a.dropna(subset=['responsibility','vulnerability'])
    long=valid.melt(id_vars=['risk','gap'],value_vars=['responsibility','vulnerability'],var_name='Measure',value_name='Rating')
    long['Measure']=long['Measure'].map({'responsibility':'Responsibility','vulnerability':'Vulnerability'})
    fig=px.bar(long,x='Rating',y='risk',color='Measure',orientation='h',barmode='group',text='Rating',
        color_discrete_map={'Responsibility':BLUE,'Vulnerability':RED},category_orders={'risk':valid['risk'].tolist(),'Measure':['Responsibility','Vulnerability']},
        hover_data={'gap':True,'Rating':True,'Measure':True,'risk':False})
    fig.update_traces(textposition='inside',insidetextanchor='end')
    fig.update_layout(height=max(950,len(valid)*45),xaxis={'title':'Expert median rating (1–5)','range':[0,5.4],'dtick':1},yaxis={'title':'','autorange':'reversed'},margin={'l':10,'r':20,'t':30,'b':20},legend={'orientation':'h','y':1.04,'title':''})
    st.plotly_chart(fig,width='stretch')
    st.caption(f'{len(valid)} rated risks shown. Ratings remain on the original 1–5 scale, including half-points.')
    if a['gap'].isna().any(): st.warning('Competitive dynamics is not rated for affected stakeholders in the supplied Word dataset. It is not plotted as zero.')
    st.selectbox('Choose a risk to compare across all actors',RISKS,key='risk')
    left,right=st.columns([1,1])
    left.button('← Back to overview', on_click=go_to, args=('1 · Ecosystem overview',))
    right.button('Compare this risk across actors →',type='primary', on_click=go_to, args=('3 · Risk comparison',))

else:
    st.header('3. Compare one risk across all actors')
    st.write('See which actor groups are judged responsible for addressing the selected risk and which are judged vulnerable to it. The gap is the difference between the two displayed medians, and missing ratings remain blank.')
    risk=st.selectbox('Risk category',RISKS,key='risk')
    d=df[df.risk==risk].set_index('actor').reindex(ACTORS).reset_index()
    long=d.melt(id_vars=['actor','gap'],value_vars=['responsibility','vulnerability'],var_name='Measure',value_name='Rating').dropna(subset=['Rating'])
    long['Measure']=long['Measure'].map({'responsibility':'Responsibility','vulnerability':'Vulnerability'})
    fig=px.bar(long,x='Rating',y='actor',color='Measure',orientation='h',barmode='group',text='Rating',color_discrete_map={'Responsibility':BLUE,'Vulnerability':RED},category_orders={'actor':ACTORS})
    fig.update_layout(height=500,xaxis={'title':'Expert median rating (1–5)','range':[0,5.5],'dtick':1},yaxis={'title':'','autorange':'reversed'},legend={'orientation':'h','y':1.08},margin={'l':10,'r':20,'t':20,'b':20})
    st.plotly_chart(fig,width='stretch')
    st.dataframe(d.rename(columns={'actor':'Actor','responsibility':'Responsibility','vulnerability':'Vulnerability','gap':'Gap','note':'Note'})[['Actor','Responsibility','Vulnerability','Gap','Note']],hide_index=True,width='stretch')
    if risk=='Competitive dynamics': st.warning('The supplied dataset does not rate affected stakeholders for this risk. The article’s supplementary chart appears to show responsibility 2 and vulnerability 4; the supplied row is retained as missing.')
    if risk=='AI welfare': st.warning('The article reports that experts interpreted AI-welfare questions inconsistently. The supplied governance-actor values also differ from Supplementary File 6; see Data and methods.')
    if risk=='Capability & robustness': st.warning('For affected stakeholders, the supplied responsibility rating differs from Supplementary File 6; see Data and methods.')
    left,right=st.columns(2)
    left.button('← Back to actor detail', on_click=go_to, args=('2 · Actor detail',))
    right.button('← Back to overview', on_click=go_to, args=('1 · Ecosystem overview',))

st.divider()
with st.expander('Data, methods and limitations', expanded=False):
    st.markdown('''**Source:** Supplied course dataset, transcribed from the study *Prioritization of Risks from Artificial Intelligence: A Delphi Study of 272 International Experts*, Supplementary File 6. The three-round Delphi study asked experts to revise judgments after reviewing anonymous group feedback; expert views are forecasts, not observed outcomes. The article is dated June 2026 and reports a study conducted in late 2025.\n\n**What the gap means:** each value is the supplied responsibility median minus the supplied vulnerability median for the same actor–risk pair. A high positive or negative gap does not by itself measure actual harm, causal responsibility, expert agreement, or legal liability. Medians hide disagreement.\n\n**Data discrepancies:** The supplied file marks affected stakeholder / competitive dynamics as not rated; Supplementary File 6 appears to show 2 responsibility and 4 vulnerability. For affected stakeholder / capability & robustness, the file gives 2 and 5 while the figure appears to show 1 and 5. For governance actor / AI welfare, the file gives 2 and 4 while the figure appears to show 5 and 2. This dashboard preserves the provided dataset without replacing values from the figure. Other discrepancies may exist.\n\n**AI welfare:** The article notes inconsistent interpretation of welfare questions and omits these estimates from its main actor chart; the supplied dataset includes them, so they remain visible with a caution.\n\n**Interpretation:** The experts were not a representative sample of all experts or the public. A forecast reflects the panel’s judgments under its definitions and scenarios, not a measured probability of harm. Developers and governance actors were generally assigned greater responsibility, while users and affected stakeholders were often rated more vulnerable; this pattern may create misaligned incentives and supports examining accountability, liability and oversight.\n\n**Study link:** [Prioritization of Risks from Artificial Intelligence (course article)](https://merceru.instructure.com/courses/114008/files/10272437?wrap=1). The course page may require a login; the dashboard itself is intended to be public.''')
