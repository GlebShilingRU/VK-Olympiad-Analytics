"""Загрузка, проверка, очистка и единообразный расчёт показателей."""
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
from statsmodels.stats.multitest import multipletests

TASKS = list(range(1, 13))
ANS = [f'Task_{i}_answer' for i in TASKS]
COR = [f'Task_{i}_correct' for i in TASKS]
TIM = [f'Task_{i}_time_spent' for i in TASKS]
REGION_MAP = {'Moskva':'Москва','москва':'Москва','мск':'Москва','г. Москва':'Москва',
              'СПб':'Санкт-Петербург','спб':'Санкт-Петербург','Санкт Петербург':'Санкт-Петербург',
              'казань':'Казань','г.Казань':'Казань'}
DEVICES = {'desktop':'Компьютер', 'mobile':'Смартфон', 'tablet':'Планшет'}

def load_data(path):
    return pd.read_csv(path)

def audit(raw):
    a, c, t = raw[ANS], raw[COR], raw[TIM]
    date_start = pd.to_datetime(raw.start_time, errors='coerce')
    date_end = pd.to_datetime(raw.end_time, errors='coerce')
    duration = (date_end-date_start).dt.total_seconds()
    mismatch = (~(a.isna().to_numpy()==c.isna().to_numpy()) | ~(a.isna().to_numpy()==t.isna().to_numpy())).any(axis=1)
    return pd.Series({
        'Строк':len(raw), 'Столбцов':raw.shape[1], 'Уникальных ID':raw.student_id.nunique(),
        'Полных дублей':raw.duplicated().sum(), 'Названий регионов':raw.region.nunique(),
        'Пустых ячеек':raw.isna().sum().sum(), 'Несогласованные пропуски':mismatch.sum(),
        'Неверный формат ответа':(~(a.isna()|a.isin([1,2,3,4]))).any(axis=1).sum(),
        'Неверный формат правильности':(~(c.isna()|c.isin([0,1]))).any(axis=1).sum(),
        'Неположительное время задания':(t.le(0)).any(axis=1).sum(),
        'Некорректная длительность':(duration.isna()|duration.le(0)).sum(),
        'Несовпадение балла':(pd.to_numeric(raw.total_score, errors='coerce')!=c.sum(axis=1)).sum(),
        'Несовпадение времени':(~np.isclose(duration,t.sum(axis=1))).sum(),
        'Необычно быстрые (все 12 по 1–3 с)':(t.ge(1)&t.le(3)).all(axis=1).sum(),
    }, name='Значение')

def clean_data(raw):
    df = raw.drop_duplicates().copy()
    df['region'] = df.region.str.strip().replace(REGION_MAP)
    for col in ANS+COR+TIM+['total_score','grade','school_number','attempts_count','disconnects']:
        df[col] = pd.to_numeric(df[col], errors='coerce')
    df['start_time'] = pd.to_datetime(df.start_time, errors='coerce')
    df['end_time'] = pd.to_datetime(df.end_time, errors='coerce')
    a,c,t = df[ANS], df[COR], df[TIM]
    duration = (df.end_time-df.start_time).dt.total_seconds()
    missing_consistent = ((a.isna().to_numpy()==c.isna().to_numpy()) & (a.isna().to_numpy()==t.isna().to_numpy())).all(axis=1)
    valid = (df.student_id.notna() & ~df.student_id.duplicated(keep=False) & df.region.notna()
        & df.grade.isin(range(5,12)) & df.school_number.gt(0) & df.device_type.isin(DEVICES)
        & df.attempts_count.ge(1) & df.disconnects.ge(0)
        & (a.isna()|a.isin([1,2,3,4])).all(axis=1)
        & (c.isna()|c.isin([0,1])).all(axis=1)
        & (t.isna()|t.gt(0)).all(axis=1) & missing_consistent
        & duration.gt(0) & np.isclose(duration,t.sum(axis=1))
        & df.total_score.eq(c.sum(axis=1)))
    invalid = df.loc[~valid].copy()
    valid_df = df.loc[valid].copy()
    fast = (valid_df[TIM].ge(1)&valid_df[TIM].le(3)).all(axis=1)
    anomalies = valid_df.loc[fast].copy()
    result = enrich(valid_df.loc[~fast].copy()).reset_index(drop=True)
    log = pd.DataFrame({'Этап':['Исходные записи','После удаления дублей','После проверки целостности','После исключения быстрых сессий'],
                        'Записей':[len(raw),len(df),len(valid_df),len(result)]})
    log['Удалено'] = -log['Записей'].diff().fillna(0).astype(int)
    return result, log, anomalies, invalid, enrich(valid_df)

def enrich(df):
    df = df.copy()
    df['duration'] = (df.end_time-df.start_time).dt.total_seconds()
    df['answered_count'] = df[ANS].count(axis=1)
    df['correct_count'] = df[COR].sum(axis=1).astype(int)
    df['incorrect_count'] = df.answered_count-df.correct_count
    df['skipped_count'] = 12-df.answered_count
    df['accuracy'] = df.correct_count/df.answered_count.replace(0,np.nan)
    df['completion_rate'] = df.answered_count/12
    df['mean_task_time'] = df[TIM].mean(axis=1)
    df['score_percent'] = df.correct_count/12*100
    df['school_id'] = df.region+' №'+df.school_number.astype(int).astype(str)
    df['all_answered'] = df.answered_count.eq(12)
    df['has_disconnect'] = df.disconnects.gt(0)
    return df

def task_long(df):
    parts = []
    cols = ['student_id','region','grade','school_id','device_type']
    for i in TASKS:
        part = df[cols+[f'Task_{i}_answer',f'Task_{i}_correct',f'Task_{i}_time_spent']].copy()
        part.columns = cols+['answer','correct','time']
        part['task'] = i
        parts.append(part)
    return pd.concat(parts,ignore_index=True)

def summarize(df, by):
    g = df.groupby(by, observed=True, dropna=False)
    return g.agg(participants=('student_id','size'),mean_score=('correct_count','mean'),
                 median_score=('correct_count','median'),mean_duration=('duration','mean'),
                 mean_task_time=('mean_task_time','mean'),mean_answered=('answered_count','mean'),
                 full_completion=('all_answered','mean'),disconnect_rate=('has_disconnect','mean'),
                 schools=('school_id','nunique')).reset_index()

def task_summary(long):
    g = long.groupby('task',observed=True)
    res = g.agg(participants=('student_id','size'),answered=('answer','count'),correct=('correct','sum'),
                mean_time=('time','mean'),median_time=('time','median')).reset_index()
    res['incorrect'] = res.answered-res.correct
    res['skipped'] = res.participants-res.answered
    res['solve_rate'] = res.correct/res.answered.replace(0,np.nan)
    res['solve_rate_all'] = res.correct/res.participants
    res['skip_rate'] = res.skipped/res.participants
    times = long.pivot_table(index='task',columns='correct',values='time',aggfunc='median').rename(columns={0.0:'median_wrong',1.0:'median_right'})
    return res.merge(times.reindex(columns=['median_wrong','median_right']),on='task',how='left')

def overview(df):
    n=len(df)
    return {'participants':n,'regions':int(df.region.nunique()),'schools':int(df.school_id.nunique()),
            'mean_score':float(df.correct_count.mean()),'median_score':float(df.correct_count.median()),
            'max_score_count':int(df.correct_count.eq(12).sum()),'zero_score_count':int(df.correct_count.eq(0).sum()),
            'mean_duration':float(df.duration.mean()),'median_duration':float(df.duration.median()),
            'mean_task_time':float(df.mean_task_time.mean()),'mean_answered':float(df.answered_count.mean()),
            'solve_rate_all':float(df.correct_count.sum()/(12*n)),
            'solve_rate':float(df.correct_count.sum()/df.answered_count.sum()),
            'skip_rate':float(df.skipped_count.sum()/(12*n)),
            'full_completion':float(df.all_answered.mean()),'disconnect_rate':float(df.has_disconnect.mean())}

def school_rank(df, min_students=10):
    school = summarize(df,['region','school_number','school_id'])
    active = school.sort_values(['participants','mean_score','school_id'], ascending=[False,False,True])
    effective = school[school.participants.ge(min_students)].sort_values(['mean_score','participants','school_id'],ascending=[False,False,True])
    return active, effective

def filter_data(df, regions=None, grades=None, devices=None):
    out = df
    for col, values in [('region',regions),('grade',grades),('device_type',devices)]:
        if values is not None:
            out=out[out[col].isin(values)]
    return out.copy()

def hypothesis_tests(df,long):
    """Пять заранее сформулированных проверок, единица наблюдения — ученик."""
    rows=[]
    def record(h,question,test,stat,p,effect,metric,n,detail):
        rows.append(dict(hypothesis=h,question=question,test=test,statistic=float(stat),p_value=float(p),
                         effect=float(effect),effect_metric=metric,n=int(n),detail=detail))
    rho,p=stats.spearmanr(df.grade,df.correct_count,alternative='greater')
    record('H1','Баллы растут с классом','Спирмен (односторонний)',rho,p,rho,'ρ',len(df),'Положительная ранговая корреляция')
    # Парное сравнение медиан у каждого ученика; одинаковый вес ученика, а не 12 зависимых ответов.
    pairs=long.dropna(subset=['correct','time']).pivot_table(index='student_id',columns='correct',values='time',aggfunc='median').dropna()
    diff=pairs[1.0]-pairs[0.0]
    w,p=stats.wilcoxon(diff,alternative='greater',zero_method='wilcox')
    ranks=stats.rankdata(abs(diff[diff.ne(0)]))
    signs=np.sign(diff[diff.ne(0)])
    rb=float(np.sum(ranks*signs)/np.sum(ranks))
    record('H2','Неверные ответы быстрее верных','Вилкоксон (парный, односторонний)',w,p,rb,'r рангово-бисериальная',len(pairs),f'Медиана разности верные − неверные: {diff.median():.1f} с')
    x=df.loc[df.has_disconnect,'correct_count']; y=df.loc[~df.has_disconnect,'correct_count']
    u,p=stats.mannwhitneyu(x,y,alternative='less')
    rb=2*u/(len(x)*len(y))-1
    record('H3','При разрывах баллы ниже','Манн–Уитни (односторонний)',u,p,rb,'r рангово-бисериальная',len(df),f'Средние: с разрывами {x.mean():.2f}, без {y.mean():.2f}')
    for h,col,q in [('H4','device_type','Баллы различаются по устройствам'),('H5','region','Баллы различаются по регионам')]:
        groups=[x.correct_count for _,x in df.groupby(col,observed=True)]
        s,p=stats.kruskal(*groups)
        eps=max(0,(s-len(groups)+1)/(len(df)-len(groups)))
        record(h,q,'Краскел–Уоллис',s,p,eps,'ε² (ранговая)',len(df),f'Групп: {len(groups)}')
    result=pd.DataFrame(rows)
    reject,p_adj,_,_=multipletests(result.p_value,alpha=.05,method='holm')
    result['p_holm']=p_adj
    result['reject_h0']=reject
    return result

def grade_adjusted_groups(df, column):
    # Прямая стандартизация: сравним групповые баллы при общей структуре классов.
    weights=df.grade.value_counts(normalize=True).sort_index()
    matrix=df.pivot_table(index=column,columns='grade',values='correct_count',aggfunc='mean')
    adjusted=matrix.mul(weights,axis=1).sum(axis=1,min_count=len(weights))
    result=summarize(df,column)
    return result.merge(adjusted.rename('grade_adjusted_score'),left_on=column,right_index=True)

def adjusted_time_test(long):
    """Дополнительная разведочная проверка H2: убираем типичное время задания."""
    data=long.assign(adjusted_time=long.time-long.groupby('task').time.transform('median'))
    pair=data.dropna(subset=['correct','adjusted_time']).pivot_table(index='student_id',columns='correct',values='adjusted_time',aggfunc='median').dropna()
    diff=pair[1.0]-pair[0.0]
    statistic,p=stats.wilcoxon(diff,alternative='greater')
    return {'n':len(pair),'median_difference':float(diff.median()),'statistic':float(statistic),'p_value':float(p)}
