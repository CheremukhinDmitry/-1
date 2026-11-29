#!/usr/bin/env python3
"""Reproduce case 1 anomalies.csv from the supplied students.csv.
Usage: python analysis_case1.py /path/to/students.csv [output.csv]
Requires pandas. Observation cutoff is specified in dataset_description.md.
"""
import sys
import pandas as pd
from pathlib import Path
src=Path(sys.argv[1]); out=Path(sys.argv[2]) if len(sys.argv)>2 else Path('anomalies.csv')
df=pd.read_csv(src,encoding='utf-8-sig')
df['Timestamp']=pd.to_datetime(df['Timestamp'],utc=True).dt.tz_convert('Europe/Moscow')
cutoff=pd.Timestamp('2026-07-01T00:00:00+03:00')
rows=[]
# Role mismatch: business description assigns manager approval to manager role.
q=df[(df.EventType=='task_completed') & (df.ActivityName=='Согласование руководителем') & (df.Role!='manager')]
for r in q.itertuples():
    rows.append({'ProcessInstanceId':r.ProcessInstanceId,'AnomalyType':'Несоответствие роли этапу',
      'Explanation':f'Этап «Согласование руководителем» закрыт ролью {r.Role}, хотя по бизнес-смыслу журнала его выполняет manager; результат {r.Result}, время {r.Timestamp.isoformat()}.'})
# Long-open tasks: creation has no completion with same TaskId; flag only manager approval >30 calendar days.
created=df[df.EventType=='task_created'].copy()
completed=set(df.loc[df.EventType=='task_completed','TaskId'].dropna().astype(str))
for r in created.itertuples():
    if str(r.TaskId) not in completed and r.ActivityName=='Согласование руководителем':
        age=(cutoff-r.Timestamp).total_seconds()/86400
        if age>30:
            rows.append({'ProcessInstanceId':r.ProcessInstanceId,'AnomalyType':'Длительное незакрытое задание',
              'Explanation':f'Задание «{r.ActivityName}» создано {r.Timestamp.isoformat()}, закрытие с тем же TaskId в журнале отсутствует; на срез 01.07.2026 прошло {int(age)} календарных дней. Требуется проверить зависшую задачу/неполноту истории.'})
pd.DataFrame(rows,columns=['ProcessInstanceId','AnomalyType','Explanation']).to_csv(out,index=False,encoding='utf-8-sig')
print(f'Сохранено {len(rows)} строк: {out}')
