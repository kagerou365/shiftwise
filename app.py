"""ShiftWise: server-side shift calculation and Excel export."""
from datetime import date, time
from io import BytesIO
from pathlib import Path
from typing import Annotated
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

ROOT = Path(__file__).resolve().parent
app = FastAPI(title='ShiftWise', docs_url=None, redoc_url=None, openapi_url=None)

@app.middleware('http')
async def secure_headers(request: Request, call_next):
    if request.method == 'POST' and request.headers.get('content-type','').split(';')[0].strip().lower() != 'application/json':
        from fastapi.responses import JSONResponse
        return JSONResponse({'detail':'JSON is required.'}, status_code=415)
    response = await call_next(request)
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['Referrer-Policy'] = 'no-referrer'
    response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    if request.url.path.startswith('/api/'):
        response.headers['Cache-Control'] = 'no-store'
    return response

class Shift(BaseModel):
    name: Annotated[str, Field(min_length=1, max_length=80)]
    day: date
    start: time
    end: time
    break_minutes: Annotated[int, Field(ge=0, le=1439, strict=True)] = 0

    @field_validator('name')
    @classmethod
    def clean_name(cls, value):
        value = value.strip()
        if not value or any(ord(c)<32 for c in value):
            raise ValueError('Invalid name')
        return value

    @field_validator('start','end')
    @classmethod
    def minute_precision(cls, value):
        if value.second or value.microsecond or value.tzinfo:
            raise ValueError('Use local HH:MM time')
        return value

class Roster(BaseModel):
    shifts: Annotated[list[Shift], Field(max_length=500)]

def calculate(shift: Shift):
    start = shift.start.hour * 60 + shift.start.minute
    end = shift.end.hour * 60 + shift.end.minute
    gross = (end - start) % 1440
    if not gross:
        raise HTTPException(422, 'Start and end times must be different.')
    if shift.break_minutes >= gross:
        raise HTTPException(422, 'Break must be shorter than the shift.')
    return {**shift.model_dump(mode='json'), 'work_minutes':gross-shift.break_minutes, 'overnight':end<start}

@app.get('/')
def index():
    return FileResponse(ROOT/'static'/'index.html')

@app.get('/health')
def health():
    return {'status':'ok'}

@app.post('/api/calculate')
def calculate_shift(shift: Shift):
    return calculate(shift)

@app.post('/api/export')
def export(roster: Roster):
    if not roster.shifts:
        raise HTTPException(422, 'Add at least one shift.')
    rows = [calculate(s) for s in roster.shifts]
    wb = Workbook()
    ws = wb.active
    ws.title = 'Shift Roster'
    ws.append(['Employee','Date','Start','End','Break (min)','Worked hours','Overnight'])
    for s, row in zip(roster.shifts, rows):
        ws.append([s.name, s.day, s.start, s.end, s.break_minutes, row['work_minutes']/60, 'Yes' if row['overnight'] else 'No'])
        # Keep user input literal even when the employee name starts with =, +, -, or @.
        ws.cell(ws.max_row,1).data_type = 's'
        for col in (3,4): ws.cell(ws.max_row,col).number_format='hh:mm'
        ws.cell(ws.max_row,2).number_format='yyyy-mm-dd'
        ws.cell(ws.max_row,6).number_format='0.00'
    last = ws.max_row
    ws.auto_filter.ref = f'A1:G{last}'
    ws.append(['TOTAL',None,None,None,None,f'=SUM(F2:F{last})'])
    ws.cell(ws.max_row,6).number_format='0.00'
    for cell in ws[1]:
        cell.fill=PatternFill('solid',fgColor='174D55'); cell.font=Font(color='FFFFFF',bold=True)
    for row in ws.iter_rows(min_row=2,max_row=last):
        for cell in row:
            if cell.row % 2 == 0: cell.fill=PatternFill('solid',fgColor='EFF7F6')
    for cell in ws[ws.max_row]: cell.font=Font(bold=True,color='174D55')
    for i,w in enumerate([32,16,13,13,16,18,14],1): ws.column_dimensions[get_column_letter(i)].width=w
    ws.freeze_panes='A2'
    ws.row_dimensions[1].height=25
    stream=BytesIO(); wb.save(stream); stream.seek(0)
    return StreamingResponse(stream,media_type='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',headers={'Content-Disposition':'attachment; filename="shift-roster.xlsx"'})

app.mount('/static', StaticFiles(directory=ROOT/'static'), name='static')
