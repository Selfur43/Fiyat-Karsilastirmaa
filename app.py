import os,io,time
from datetime import date
from decimal import Decimal
import pandas as pd
import streamlit as st
from database import connect,save_source,master,resolve,approve
from readers import excel,email_quotes,number
st.set_page_config(page_title='Purchasing Quick Quote',layout='wide')
st.title('Purchasing Intelligence | Quick Quote')
st.warning('Veriler yalnızca BT onaylı sunucuda kullanılmalı. Streamlit Community Cloud yerel SQLite verilerini kalıcı tutmaz.')
path=os.environ.get('PURCHASING_DB','/tmp/purchasing.sqlite3');db=connect(path)
page=st.sidebar.radio('Sayfa',['Temel Excel yükleme','Material / Supplier Master','Yeni MSG ve teklifler','Fiyat karşılaştırması','Teklif onayı'])
if page=='Temel Excel yükleme':
 files=st.file_uploader('Excel kaynakları',type=['xlsx','xlsm'],accept_multiple_files=True)
 if st.button('Kaynakları sırayla işle'):
  for f in files or []:
   with st.status(f'{f.name} okunuyor',expanded=True) as box:
    start=time.monotonic()
    try:
     data=f.getvalue();rows,issues=excel(data)
     if not rows:box.update(label='Tanınan kayıt yok',state='error');st.dataframe(pd.DataFrame(issues));continue
     sid,new=save_source(db,f.name,data,records=rows)
     box.update(label=f'{f.name}: {len(rows)} kayıt / {time.monotonic()-start:.1f} sn',state='complete')
     st.dataframe(pd.DataFrame(issues))
    except Exception as e:box.update(label='Hata',state='error');st.error(str(e))
 st.dataframe(pd.read_sql_query('SELECT name,substr(sha,1,12) hash,imported FROM sources',db),hide_index=True)
elif page=='Material / Supplier Master':
 st.caption('Onaylı kimlikler olmadan yeni teklif otomatik karşılaştırılmaz.')
 kind=st.selectbox('Kimlik türü',['material','supplier'])
 alias=st.text_input('Kaynak kodu / adı');canonical=st.text_input('Onaylı merkezi ID')
 if st.button('Eşleştirmeyi onayla'):
  try:master(db,kind,alias,canonical);st.success('Kaydedildi')
  except Exception as e:st.error(str(e))
 st.dataframe(pd.read_sql_query('SELECT * FROM masters',db),hide_index=True)
elif page=='Yeni MSG ve teklifler':
 files=st.file_uploader('MSG veya EML',type=['msg','eml'],accept_multiple_files=True)
 if st.button('Mesajları sırayla işle'):
  for f in files or []:
   with st.status(f'{f.name} okunuyor',expanded=True) as box:
    try:
     blob=f.getvalue();quotes,issues=email_quotes(blob,f.name)
     if quotes:save_source(db,f.name,blob,quotes=quotes)
     box.update(label=f'{len(quotes)} teklif adayı',state='complete')
     if issues:st.dataframe(pd.DataFrame(issues))
    except Exception as e:box.update(label='Hata',state='error');st.error(str(e))
 st.dataframe(pd.read_sql_query('SELECT code,supplier,price,currency,sent_at,location,status FROM quotes ORDER BY id DESC LIMIT 300',db),hide_index=True)
elif page=='Fiyat karşılaştırması':
 code=st.text_input('Material Code')
 if code:
  material=resolve(db,'material',code)
  if not material:st.warning('Malzeme Master onayı bulunamadı.')
  else:
   raw=pd.read_sql_query('SELECT code,supplier,year,month,qty,price,currency,unit,sheet,cell FROM records',db)
   raw['canonical']=raw.code.map(lambda x:resolve(db,'material',x))
   matched=raw[raw.canonical==material].copy()
   st.dataframe(matched,hide_index=True)
   offers=pd.read_sql_query('SELECT id,code,supplier,price,currency,sent_at,status FROM quotes',db)
   offers['canonical']=offers.code.map(lambda x:resolve(db,'material',x))
   st.dataframe(offers[offers.canonical==material],hide_index=True)
   st.caption('Doğrulanmış mevcut EUR/PCS fiyat, yeni EUR/PCS fiyat ve yıllık hacim girildiğinde tasarruf hesaplanır.')
   a=st.number_input('Mevcut EUR/PCS',min_value=0.0);b=st.number_input('Yeni EUR/PCS',min_value=0.0);q=st.number_input('Onaylı yıllık adet',min_value=0.0)
   if a>0 and b>0 and q>0:
    delta=Decimal(str(a))-Decimal(str(b));st.metric('Potansiyel yıllık tasarruf',f'{delta*Decimal(str(q)):,.2f} EUR');st.metric('Fiyat farkı',f'{delta/Decimal(str(a))*100:.2f}%')
else:
 rows=pd.read_sql_query('SELECT * FROM quotes ORDER BY id DESC LIMIT 300',db)
 st.dataframe(rows,hide_index=True)
 pending=rows[rows.status=='REVIEW_REQUIRED'] if not rows.empty else rows
 if not pending.empty:
  ident=st.selectbox('Teklif ID',pending.id.tolist());approver=st.text_input('Onaylayan')
  if st.button('Onayla'):
   try:approve(db,int(ident),approver);st.success('Teklif geçmişine kaydedildi');st.rerun()
   except Exception as e:st.error(str(e))
