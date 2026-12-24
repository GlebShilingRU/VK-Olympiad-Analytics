"""Локальный интерактивный дашборд олимпиады: streamlit run dashboard/app.py."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pandas as pd
import streamlit as st
import plotly.express as px
from src.analysis import DEVICES,filter_data,overview,summarize,task_long,task_summary,school_rank

st.set_page_config(page_title='Аналитика олимпиады',layout='wide')
st.markdown('''<style>
.block-container{max-width:1260px;padding-top:2rem;padding-bottom:2rem}
[data-testid="stMetric"]{background:rgba(130,140,155,0.15);padding:1rem;border-radius:12px}
h1,h2,h3{letter-spacing:-.03em}
</style>''',unsafe_allow_html=True)
@st.cache_data
def read_clean():
    return pd.read_csv(ROOT/'data/olympiad_cleaned.csv')
if not (ROOT/'data/olympiad_cleaned.csv').exists():
    st.error('Сначала выполните olympiad_analysis.ipynb.');st.stop()
df=read_clean()
st.title('Аналитика результатов олимпиады')
st.caption('Очищенные данные · 10 апреля 2026 г. · 12 заданий')
with st.sidebar:
    st.header('Фильтры')
    regions=st.multiselect('Регионы',sorted(df.region.unique()),default=sorted(df.region.unique()))
    grades=st.multiselect('Классы',sorted(df.grade.unique()),default=sorted(df.grade.unique()))
    devices=st.multiselect('Устройства',list(DEVICES),default=list(DEVICES),format_func=DEVICES.get)
    st.caption('Выберите один или несколько вариантов. Пустой выбор исключает все записи.')
sub=filter_data(df,regions,grades,devices)
if sub.empty:
    st.info('Нет участников с выбранными фильтрами. Измените условия.');st.stop()
s=overview(sub); long=task_long(sub)
cols=st.columns(4)
for col,label,value in zip(cols,['Участники','Средний балл','Ответили на все задания','Средняя длительность'],[f"{s['participants']:,}".replace(',',' '),f"{s['mean_score']:.2f} / 12",f"{s['full_completion']:.1%}",f"{s['mean_duration']/60:.1f} мин"]):
    col.metric(label,value)
def display_chart(fig):
    fig.update_layout(height=360,margin=dict(l=12,r=12,t=40,b=12),template='plotly_white',showlegend=False)
    st.plotly_chart(fig,width='stretch')
def group_table(group,key):
    t=summarize(sub,group)
    st.dataframe(t.assign(full_completion=(100*t.full_completion).round(1),disconnect_rate=(100*t.disconnect_rate).round(1),mean_duration=(t.mean_duration/60).round(2)).rename(columns={'participants':'Участники','mean_score':'Средний балл','mean_duration':'Длительность, мин','full_completion':'Все ответы, %','disconnect_rate':'Разрывы, %'}),hide_index=True,key=key)
tab1,tab2,tab3,tab4=st.tabs(['Обзор','Задания','Регионы и школы','Техника'])
with tab1:
    c1,c2=st.columns(2)
    with c1:
        counts=sub.correct_count.value_counts().reindex(range(13),fill_value=0).rename_axis('Балл').reset_index(name='Участники')
        display_chart(px.bar(counts,x='Балл',y='Участники',title='Распределение баллов',color_discrete_sequence=['#1877D6']))
    with c2:
        t=summarize(sub,'grade');display_chart(px.line(t,x='grade',y='mean_score',markers=True,range_y=[0,12],title='Средний балл по классам',labels={'grade':'Класс','mean_score':'Средний балл'}))
    group_table('grade','grades')
with tab2:
    t=task_summary(long).assign(Решаемость=lambda x:100*x.solve_rate,Пропуски=lambda x:100*x.skip_rate)
    c1,c2=st.columns(2)
    with c1:display_chart(px.bar(t,x='task',y='Решаемость',range_y=[0,100],title='Верные среди ответов, %',labels={'task':'Задание'}))
    with c2:display_chart(px.bar(t,x='task',y='median_time',title='Медианное время, с',labels={'task':'Задание','median_time':'Секунды'},color_discrete_sequence=['#0F9D8F']))
    st.dataframe(t[['task','answered','correct','incorrect','skipped','Решаемость','Пропуски','mean_time','median_time']].round(2),hide_index=True)
    st.download_button('Скачать статистику заданий',t.to_csv(index=False).encode('utf-8-sig'),'tasks.csv','text/csv')
with tab3:
    t=summarize(sub,'region').sort_values('mean_score')
    c1,c2=st.columns(2)
    with c1:display_chart(px.bar(t,x='participants',y='region',orientation='h',title='Участники по регионам',labels={'participants':'Участники','region':'Регион'}))
    with c2:display_chart(px.bar(t,x='mean_score',y='region',orientation='h',range_x=[0,12],title='Средний балл',labels={'mean_score':'Балл','region':'Регион'},color_discrete_sequence=['#0F9D8F']))
    st.subheader('Школы')
    min_n=st.slider('Минимум участников для рейтинга по баллу',1,30,10)
    active,effective=school_rank(sub,min_n)
    st.dataframe(active[['school_id','participants','mean_score']].head(10).round(2),hide_index=True)
    st.caption(f'Топ по баллам среди школ с численностью от {min_n}')
    st.dataframe(effective[['school_id','participants','mean_score']].head(10).round(2),hide_index=True)
    group_table('region','regions')
with tab4:
    c1,c2=st.columns(2)
    with c1:
        t=summarize(sub,'device_type');t['Устройство']=t.device_type.map(DEVICES)
        display_chart(px.bar(t,x='Устройство',y='participants',title='Используемые устройства',labels={'participants':'Участники'}))
    with c2:
        t=sub.disconnects.value_counts().sort_index().rename_axis('Разрывы').reset_index(name='Участники')
        display_chart(px.bar(t,x='Разрывы',y='Участники',title='Разрывы соединения',color_discrete_sequence=['#E08A35']))
    group_table('device_type','devices');group_table('disconnects','disconnects')
st.caption('Источник: olympiad_results.csv. Сравнения описательные; фильтры меняют состав выборки.')
