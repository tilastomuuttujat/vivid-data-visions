import sqlite3,sys
from pathlib import Path
from nordic_expanded_import import load
from turso_indicators import create,names
from gmd_nordic_import import insert_stmt,select_stmt
records,counts=load(Path(sys.argv[1]),Path(sys.argv[2]))
conn=sqlite3.connect(':memory:')
for table in ('indicator_series','indicator_values'):conn.execute(create(table))
def sql(s):
    return conn.execute(s['sql'],[None if a['type']=='null' else int(a['value']) if a['type']=='integer' else a['value'] for a in s['args']])
for i in range(2):
 for sr,vr in records:
    sql(insert_stmt('indicator_series',[sr]));sql(insert_stmt('indicator_values',vr))
    assert [list(r) for r in sql(select_stmt('indicator_series',sr[1]))]==[sr]
    assert [list(r) for r in sql(select_stmt('indicator_values',sr[1]))]==vr
 assert conn.execute('select count(*) from public__indicator_series').fetchone()[0]==106
 assert conn.execute('select count(*) from public__indicator_values').fetchone()[0]==22487
print('PASS exact round-trip and idempotent insertion in SQLite')
