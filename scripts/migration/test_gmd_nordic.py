import sqlite3, json, unittest, sys
from pathlib import Path
from gmd_nordic_import import load, records, migrate_one
from turso_indicators import create

class Local:
    def __init__(self):
        self.c=sqlite3.connect(':memory:');self.baton=True
        for t in ['indicator_series','indicator_values']:self.c.execute(create(t))
    def execute(self, statements,close=False):
        out=[]
        for st in statements:
            args=[None if a['type']=='null' else int(a['value']) if a['type']=='integer' else a['value'] for a in st.get('args',[])]
            cur=self.c.execute(st['sql'],args)
            rows=cur.fetchall()
            out.append({'rows':[[{'type':'null'} if x is None else {'type':'integer','value':str(x)} if type(x)==int else {'type':'text','value':x} for x in r] for r in rows]})
        return out

class Test(unittest.TestCase):
    def test_all_and_idempotency(self):
        d,c=load(Path(__file__).with_name('nordic.json.gz'));db=Local()
        for s in d['series']:migrate_one(db,s,d)
        self.assertEqual(db.c.execute('select count(*) from public__indicator_values').fetchone()[0],58366)
        for s in d['series']:migrate_one(db,s,d)
        self.assertEqual(db.c.execute('select count(*) from public__indicator_values').fetchone()[0],58366)
        s=d['series'][0];key=records(s,d)[0][1]
        db.c.execute('update public__indicator_values set value=? where series_key=?',('wrong',key));db.c.commit()
        with self.assertRaises(ValueError):migrate_one(db,s,d)
        self.assertEqual(db.c.execute('select count(*) from public__indicator_values where series_key=? and value=?',(key,'wrong')).fetchone()[0],len(s['values']))
if __name__=='__main__':unittest.main()
