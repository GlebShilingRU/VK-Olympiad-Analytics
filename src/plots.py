"""Переиспользуемые графики во всех локальных отчётах."""
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from .analysis import summarize, task_summary, task_long, DEVICES

BLUE='#1877D6'; NAVY='#172D46'; TEAL='#0F9D8F'; ORANGE='#E08A35'
def style():
    sns.set_theme(style='whitegrid',font='DejaVu Sans',palette=[BLUE,TEAL,ORANGE])
    plt.rcParams.update({'axes.spines.top':False,'axes.spines.right':False,'axes.labelcolor':NAVY,
                         'axes.titleweight':'bold','axes.titlesize':13,'figure.dpi':110,'savefig.dpi':160,'pdf.fonttype':42})
def finish(fig):
    fig.tight_layout()
    return fig
def score_plot(df):
    fig,ax=plt.subplots(figsize=(8,3.8))
    counts=df.correct_count.value_counts().reindex(range(13),fill_value=0)
    ax.bar(counts.index,counts.values,color=BLUE)
    ax.set(xlabel='Итоговый балл из 12',ylabel='Участники',xticks=range(13),title='Распределение итоговых баллов')
    return finish(fig)
def task_plot(ts):
    fig,axs=plt.subplots(1,2,figsize=(11,4))
    sorted_ts=ts.sort_values('solve_rate')
    colors=[ORANGE if v<.4 else BLUE if v<.55 else TEAL for v in sorted_ts.solve_rate]
    axs[0].barh(sorted_ts.task.astype(str),sorted_ts.solve_rate*100,color=colors)
    axs[0].set(xlim=(0,100),xlabel='% верных среди ответов',ylabel='Задание',title='Решаемость')
    axs[1].bar(ts.task,ts.median_time,color=BLUE,label='Медиана')
    axs[1].plot(ts.task,ts.mean_time,color=ORANGE,marker='o',label='Среднее')
    axs[1].set(xlabel='Задание',ylabel='Секунды',xticks=range(1,13),title='Время ответа')
    axs[1].legend()
    return finish(fig)
def time_by_correct(ts):
    fig,ax=plt.subplots(figsize=(9,4))
    ax.plot(ts.task,ts.median_wrong,'o-',label='Неверные',color=ORANGE)
    ax.plot(ts.task,ts.median_right,'o-',label='Верные',color=TEAL)
    ax.set(xlabel='Задание',ylabel='Медианное время, с',xticks=range(1,13),title='Время ответа в зависимости от правильности')
    ax.legend()
    return finish(fig)
def grade_plot(df):
    t=summarize(df,'grade')
    fig,axs=plt.subplots(1,2,figsize=(10,4))
    axs[0].bar(t.grade,t.participants,color=BLUE)
    axs[0].set(xlabel='Класс',ylabel='Участники',title='Аудитория по классам',xticks=range(5,12))
    axs[1].plot(t.grade,t.mean_score,'o-',color=TEAL)
    axs[1].set(xlabel='Класс',ylabel='Средний балл из 12',ylim=(0,12),title='Результативность по классу',xticks=range(5,12))
    return finish(fig)
def group_plot(table,col,label):
    t=table.sort_values('mean_score')
    fig,axs=plt.subplots(1,2,figsize=(11,5),sharey=True)
    axs[0].barh(t[col].astype(str),t.participants,color=BLUE)
    axs[0].set(xlabel='Участники',title='Активность')
    axs[1].barh(t[col].astype(str),t.mean_score,color=TEAL)
    axs[1].set(xlabel='Средний балл из 12',xlim=(0,12),title='Результативность')
    fig.suptitle(label,fontweight='bold',y=1.02)
    return finish(fig)
def heatmap(long):
    table=long.pivot_table(index='grade',columns='task',values='correct',aggfunc='mean')*100
    fig,ax=plt.subplots(figsize=(11,4))
    sns.heatmap(table,annot=True,fmt='.0f',cmap='YlGnBu',vmin=0,vmax=100,ax=ax,cbar_kws={'label':'% верных среди ответов'})
    ax.set(xlabel='Задание',ylabel='Класс',title='Решаемость по классам')
    return finish(fig)
def duration_plot(full, clean):
    fig,axs=plt.subplots(1,2,figsize=(10,4))
    axs[0].hist(full.duration,bins=np.arange(0,1251,50),color=BLUE)
    axs[0].set(xlabel='Длительность, с',ylabel='Участники',title='До исключения быстрых сессий')
    axs[1].hist(clean.duration,bins=25,color=TEAL)
    axs[1].set(xlabel='Длительность, с',title='После исключения')
    return finish(fig)
def save_figure(fig,path):
    fig.savefig(path,bbox_inches='tight',facecolor='white')
    return fig
