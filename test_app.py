"""Run with: python -m unittest -v test_app.py"""
import unittest
from io import BytesIO
from openpyxl import load_workbook
from pydantic import ValidationError
from fastapi import HTTPException
from app import Shift, Roster, calculate, export, health

BASE = dict(name='Test Employee', day='2026-11-28', start='08:00', end='17:00', break_minutes=30)

class ShiftTests(unittest.TestCase):
    def test_day_shift(self):
        self.assertEqual(calculate(Shift(**BASE))['work_minutes'], 510)

    def test_overnight(self):
        result = calculate(Shift(**{**BASE, 'start':'22:00', 'end':'06:00'}))
        self.assertEqual(result['work_minutes'],450)
        self.assertTrue(result['overnight'])

    def test_midnight(self):
        self.assertEqual(calculate(Shift(**{**BASE,'start':'23:00','end':'00:00','break_minutes':0}))['work_minutes'],60)

    def test_one_minute(self):
        self.assertEqual(calculate(Shift(**{**BASE,'start':'23:59','end':'00:00','break_minutes':0}))['work_minutes'],1)

    def test_invalid_fields(self):
        for field, value in [('name',' '),('name','x'*81),('name','bad\x01'),('day','2026-02-30'),('start','25:00'),('start','08:00:01'),('start','08:00Z'),('break_minutes',-1),('break_minutes',1440),('break_minutes',1.5),('break_minutes',True)]:
            with self.subTest(field=field,value=value), self.assertRaises(ValidationError):
                Shift(**{**BASE,field:value})

    def test_invalid_duration(self):
        for change in [dict(end='08:00'),dict(break_minutes=540),dict(break_minutes=541)]:
            with self.subTest(change=change), self.assertRaises(HTTPException):
                calculate(Shift(**{**BASE,**change}))

    def test_name_trimmed(self):
        self.assertEqual(Shift(**{**BASE,'name':'  Alex  '}).name,'Alex')

    def test_roster_limit(self):
        self.assertEqual(len(Roster(shifts=[BASE]*500).shifts),500)
        with self.assertRaises(ValidationError): Roster(shifts=[BASE]*501)

    def test_empty_export(self):
        with self.assertRaises(HTTPException): export(Roster(shifts=[]))

    def test_export_revalidates_duration(self):
        with self.assertRaises(HTTPException): export(Roster(shifts=[{**BASE,'break_minutes':600}]))

    def test_excel_contents(self):
        # Capture Workbook.save without running an event loop or HTTP server.
        from unittest.mock import patch
        from openpyxl import Workbook
        original = Workbook.save
        captured = BytesIO()
        def capture(wb, stream):
            original(wb, captured)
            stream.write(captured.getvalue())
        with patch.object(Workbook,'save',capture):
            response=export(Roster(shifts=[{**BASE,'name':'=1+1'}, {**BASE,'name':'Night','start':'22:00','end':'06:00'}]))
        wb=load_workbook(BytesIO(captured.getvalue()))
        ws=wb.active
        self.assertEqual(ws['A2'].value,'=1+1')
        self.assertEqual(ws['A2'].data_type,'s')
        self.assertEqual(ws['F2'].value,8.5)
        self.assertEqual(ws['F3'].value,7.5)
        self.assertEqual(ws['G3'].value,'Yes')
        self.assertEqual(ws['F4'].value,'=SUM(F2:F3)')
        self.assertEqual(ws.freeze_panes,'A2')
        self.assertEqual(ws.auto_filter.ref,'A1:G3')
        self.assertIn('spreadsheetml',response.media_type)
        self.assertEqual(ws['B2'].number_format,'yyyy-mm-dd')

    def test_health(self):
        self.assertEqual(health(),{'status':'ok'})

if __name__=='__main__': unittest.main()
