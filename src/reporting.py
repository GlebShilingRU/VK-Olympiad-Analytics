"""Региональные мини-отчёты и экспорт PDF (две страницы на регион)."""
from pathlib import Path
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
from .analysis import overview,summarize,task_long,task_summary,school_rank
from .plots import BLUE,NAVY,TEAL,score_plot,task_plot,grade_plot,style

def generate_region_report(df,region,min_students=10):
    sub=df[df.region.eq(region)]
    if sub.empty:
        raise ValueError(f'Нет данных для региона: {region}')
    active,effective=school_rank(sub,min_students)
    return {'region':region,'min_students':min_students,'summary':overview(sub),'benchmark':overview(df),
            'grades':summarize(sub,'grade'),'tasks':task_summary(task_long(sub)),
            'top_active':active.head(5),'top_score':effective.head(5),
            'technical':summarize(sub,'device_type'),
            'figures':[score_plot(sub),grade_plot(sub),task_plot(task_summary(task_long(sub)))]}

def _heading(fig,title,subtitle):
    fig.text(.07,.94,title,size=20,color=NAVY,weight='bold')
    fig.text(.07,.90,subtitle,size=10,color='#53667c')
def _table(ax,data,headers):
    ax.axis('off')
    tab=ax.table(cellText=data,colLabels=headers,cellLoc='center',loc='center',bbox=[0,0,1,1])
    tab.auto_set_font_size(False); tab.set_fontsize(9)
    for (r,c),cell in tab.get_celld().items():
        cell.set_edgecolor('#e1e7ee')
        if r==0: cell.set_facecolor(NAVY);cell.set_text_props(color='white',weight='bold')
        elif r%2==0:cell.set_facecolor('#f0f5fa')

def export_region_pdf(report,path):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    s,b=report['summary'],report['benchmark']; r=report['region']; grade=report['grades'];tasks=report['tasks']
    with PdfPages(path) as pdf:
        fig=plt.figure(figsize=(8.27,11.69),facecolor='white')
        _heading(fig,f'{r}: результаты олимпиады','10.04.2026  /  Очищенные данные')
        for x,value,label in [(.07,f"{s['participants']:,}".replace(',',' '),'Участников'),(.37,f"{s['mean_score']:.2f} / 12",'Средний балл'),(.69,f"{s['full_completion']:.1%}",'Ответили на всё')]:
            fig.text(x,.83,value,fontsize=23,color=BLUE,weight='bold');fig.text(x,.80,label,fontsize=10,color=NAVY)
        fig.text(.07,.75,f"Общий средний балл: {b['mean_score']:.2f}   |   Средняя сессия региона: {s['mean_duration']/60:.1f} мин",fontsize=10)
        ax=fig.add_axes([.12,.51,.79,.19])
        ax.bar(grade.grade,grade.participants,color=BLUE);ax.set(title='Участники по классам',ylabel='Количество',xticks=range(5,12))
        ax=fig.add_axes([.12,.28,.79,.17])
        ax.plot(grade.grade,grade.mean_score,'o-',color=TEAL);ax.axhline(b['mean_score'],color='#8798a8',ls='--',label='Общее среднее');ax.set(xlabel='Класс',ylabel='Балл',ylim=(0,12),xticks=range(5,12),title='Средний балл по классам');ax.legend(fontsize=8,loc='lower right')
        fig.text(.07,.21,'Топ-5 школ по активности',size=13,weight='bold',color=NAVY)
        a=report['top_active'];_table(fig.add_axes([.07,.065,.86,.12]),[[f"№ {int(x.school_number)}",str(x.participants),f'{x.mean_score:.2f}'] for x in a.itertuples()],['Школа','Участники','Средний балл'])
        fig.text(.07,.03,'Источник: olympiad_results.csv | 1 / 2',size=8,color='#53667c');pdf.savefig(fig);plt.close(fig)
        fig=plt.figure(figsize=(8.27,11.69),facecolor='white');_heading(fig,f'{r}: задания и школы','Решаемость = верные ответы / данные ответы')
        ax=fig.add_axes([.12,.62,.79,.23]);ax.bar(tasks.task,tasks.solve_rate*100,color=TEAL);ax.set(title='Доля правильных ответов по заданиям',ylabel='%',ylim=(0,100),xticks=range(1,13))
        ax=fig.add_axes([.12,.38,.79,.18]);ax.plot(tasks.task,tasks.median_time,'o-',color=BLUE,label='Медиана');ax.plot(tasks.task,tasks.mean_time,'o--',color='#e08a35',label='Среднее');ax.set(title='Время решения',xlabel='Задание',ylabel='Секунды',xticks=range(1,13));ax.legend()
        fig.text(.07,.30,f"Топ-5 школ по баллу (от {report['min_students']} участников)",size=13,weight='bold',color=NAVY)
        t=report['top_score'];_table(fig.add_axes([.07,.14,.86,.13]),[[f"№ {int(x.school_number)}",str(x.participants),f'{x.mean_score:.2f}'] for x in t.itertuples()],['Школа','Участники','Средний балл'])
        fig.text(.07,.09,f"Разрывы связи: {s['disconnect_rate']:.1%} участников. Пропущено {s['skip_rate']:.1%} заданий.",size=10,color=NAVY)
        fig.text(.07,.06,'Рейтинги описательные; возрастной состав школ может различаться.',size=9,color='#53667c')
        fig.text(.07,.03,'Источник: olympiad_results.csv | 2 / 2',size=8,color='#53667c');pdf.savefig(fig);plt.close(fig)
    return path

def export_all_regions(df,folder,min_students=10):
    style();folder=Path(folder);paths=[]
    for region in sorted(df.region.unique()):
        report=generate_region_report(df,region,min_students)
        paths.append(export_region_pdf(report,folder/f'{region}.pdf'))
        for fig in report['figures']:plt.close(fig)
    return paths
