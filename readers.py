from io import BytesIO
from decimal import Decimal
from datetime import datetime
import re
from openpyxl import load_workbook

def number(v):
 try:
  if v is None:return None
  s=str(v).replace(' ','')
  if ',' in s and '.' in s:s=s.replace('.','').replace(',','.') if s.rfind(',')>s.rfind('.') else s.replace(',','')
  else:s=s.replace(',','.')
  d=Decimal(s);return str(d) if d.is_finite() else None
 except Exception:return None

def excel(blob):
 w=load_workbook(BytesIO(blob),read_only=True,data_only=True);out=[];issues=[]
 try:
  for sh in w:
   header=None
   for rn,row in enumerate(sh.iter_rows(values_only=True),1):
    if rn<=80:
     labels={str(v or '').strip().casefold():i for i,v in enumerate(row)}
     if {'malzeme kodu','firma','net alım','dönem','yıl'}<=labels.keys():header=('volume',labels,rn);continue
     if {'material code','supplier'}<=labels.keys() and any('unit price' in x for x in labels):header=('price',labels,rn);continue
     if {'drawing nr','supplier','unit price'}<=labels.keys():header=('sample',labels,rn);continue
    if not header or rn<=header[2]:continue
    kind,h,_=header
    def get(k):return row[h[k]] if k in h and h[k]<len(row) else None
    code=get('malzeme kodu' if kind=='volume' else 'material code' if kind=='price' else 'drawing nr');supplier=get('firma' if kind=='volume' else 'supplier')
    if not code or not supplier:continue
    if kind=='volume':
     qty=number(get('net alım'));year=get('yıl');month=get('dönem')
     if qty is None or not str(year).isdigit():continue
     months=['ocak','şubat','mart','nisan','mayıs','haziran','temmuz','ağustos','eylül','ekim','kasım','aralık']
     m=months.index(str(month).strip().lower())+1 if str(month).strip().lower() in months else int(month) if str(month).isdigit() and 1<=int(month)<=12 else None
     out.append(dict(code=str(code),supplier=str(supplier),year=int(year),month=m,qty=qty,kind='ACTUAL_MONTHLY',sheet=sh.title,cell=str(rn)))
    else:
     cols=[(k,v) for k,v in h.items() if k.startswith('unit price')]
     for name,j in cols:
      if j>=len(row) or number(row[j]) is None:continue
      cur='EUR' if '€' in name or 'eur' in name else 'USD' if '$' in name or 'usd' in name else 'TRY' if 'tl' in name else 'UNKNOWN'
      out.append(dict(code=str(code),supplier=str(supplier),price=number(row[j]),currency=cur,unit='PCS' if kind=='price' else 'UNKNOWN',kind='PRICE_CANDIDATE',sheet=sh.title,cell=f'{rn}:{j+1}'))
   if not any(r['sheet']==sh.title for r in out):issues.append({'sheet':sh.title,'reason':'NO_RECOGNIZED_RECORDS'})
 finally:w.close()
 return out,issues

CUT=re.compile(r'(?im)^\s*(?:From:|Gönderen:|-----Original Message-----|On .{6,120} wrote:)')
PAT=re.compile(r'(?i)\b([A-Z0-9][A-Z0-9._-]{3,})\s+(?:numaral[ıi]\s+ürün\s+için\s+fiyat[ıi]m[ıi]z\s+|için\s+)([\d.,]+)\s*(EUR|EURO|USD|TRY|TL)\b')

def email_quotes(blob,filename):
 if filename.lower().endswith('.msg'):
  import extract_msg
  m=extract_msg.openMsg(BytesIO(blob))
  try:body=str(m.body or '');sender=str(m.sender or '');sent=str(m.date or '')
  finally:m.close()
 else:
  from email import policy
  from email.parser import BytesParser
  m=BytesParser(policy=policy.default).parsebytes(blob)
  part=m.get_body(preferencelist=('plain',));body=part.get_content() if part else '';sender=str(m.get('From',''));sent=str(m.get('Date',''))
 hit=CUT.search(body)
 if hit:body=body[:hit.start()]
 quotes=[];issues=[]
 for i,line in enumerate(body.splitlines(),1):
  matches=list(PAT.finditer(line))
  if len(matches)>1:issues.append({'line':i,'reason':'AMBIGUOUS_MULTIPLE_OFFERS'});continue
  if matches:
   match=matches[0];p=number(match[2]);cur={'EURO':'EUR','TL':'TRY'}.get(match[3].upper(),match[3].upper())
   if p:quotes.append(dict(code=match[1].upper(),supplier=sender,price=p,currency=cur,sent_at=sent,location=f'line {i}'))
  elif re.search(r'(?i)\bEUR|USD|TRY\b',line):issues.append({'line':i,'reason':'UNPARSED_PRICE_TEXT'})
 return quotes,issues
