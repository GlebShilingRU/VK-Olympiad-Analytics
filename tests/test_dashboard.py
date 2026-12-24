"""Проверка UI без запуска сетевого сервера Streamlit."""
import unittest
from pathlib import Path
from streamlit.testing.v1 import AppTest
ROOT=Path(__file__).resolve().parents[1]
class TestDashboard(unittest.TestCase):
    def test_dashboard_and_filters(self):
        app=AppTest.from_file(str(ROOT/'dashboard'/'app.py'),default_timeout=45).run()
        self.assertEqual(len(app.exception),0)
        self.assertEqual(app.metric[0].value,'7 928')
        app.multiselect[0].set_value(['Москва']).run()
        self.assertEqual(len(app.exception),0)
        self.assertEqual(app.metric[0].value,'824')
        app.multiselect[0].set_value([]).run()
        self.assertEqual(len(app.exception),0)
        self.assertTrue(len(app.info)>0)
if __name__=='__main__':unittest.main()
