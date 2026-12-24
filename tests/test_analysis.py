import unittest
from pathlib import Path
import pandas as pd
from src.analysis import *
ROOT=Path(__file__).resolve().parents[1]

class TestOlympiad(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw=load_data(ROOT/'data/olympiad_results.csv')
        cls.df,cls.log,cls.anomalies,cls.invalid,cls.full=clean_data(cls.raw)
        cls.long=task_long(cls.df)
    def test_clean(self):
        self.assertEqual(len(self.raw),8037)
        self.assertEqual(len(self.df),7928)
        self.assertEqual(len(self.anomalies),72)
        self.assertEqual(len(self.invalid),0)
        self.assertTrue(self.df.student_id.is_unique)
        self.assertEqual(self.df.region.nunique(),10)
        self.assertEqual(self.df.school_id.nunique(),590)
    def test_metrics(self):
        d=self.df
        self.assertTrue(d.correct_count.eq(d.total_score).all())
        self.assertTrue(d.answered_count.eq(d.correct_count+d.incorrect_count).all())
        self.assertTrue(d.answered_count.add(d.skipped_count).eq(12).all())
        self.assertTrue(d.duration.eq(d[TIM].sum(axis=1)).all())
        self.assertEqual(int(d.correct_count.sum()),43978)
        self.assertEqual(int(d.skipped_count.sum()),3755)
    def test_summary(self):
        t=task_summary(self.long)
        self.assertEqual(len(self.long),12*len(self.df))
        self.assertEqual(t.correct.sum(),self.df.correct_count.sum())
        self.assertEqual(t.skipped.sum(),self.df.skipped_count.sum())
        self.assertEqual(summarize(self.df,'region').participants.sum(),len(self.df))
        self.assertEqual(len(school_rank(self.df)[0]),590)
        self.assertEqual(len(filter_data(self.df,[])),0)
        self.assertEqual(len(filter_data(self.df,['Москва'])),824)
    def test_hypotheses(self):
        t=hypothesis_tests(self.df,self.long)
        self.assertEqual(t.reject_h0.tolist(),[True,True,False,False,False])
        self.assertTrue(t.p_holm.ge(t.p_value).all())

if __name__=='__main__':unittest.main()
