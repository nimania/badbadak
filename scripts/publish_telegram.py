import json,os,re,html,sys,time,argparse,datetime as dt,urllib.request,urllib.parse,io,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
STATE=ROOT/'data/telegram-published.json'
EDITORIAL=ROOT/'data/telegram-editorial.json'
CHANNEL_URL='https://t.me/badbadakmedia'
SOURCES=[('featured-news.json','featured'),('stories.json','story'),('meshki-news-feed.json','meshki'),('bartarinha-feed.json','external'),('rokna-feed.json','external'),('7sobh-feed.json','external')]
MATCH=re.compile('بازیگر|خواننده|سینما|سریال|هنرمند|کنسرت|سلبریتی|فیلم|چهره|آرایش|زیبایی|پوست|پوشاک|لباس|استایل|فشن|خوراک|غذا|رستوران|آشپزی|قهوه|شیرینی|سلامت|پزشکی|بیماری|درمان|گردشگری|هتل|سفر|فناوری|تکنولوژی|گجت|آیفون|حادثه|تصادف|آتش.?سوزی|جنجال|حاشیه|قتل|شهربازی|عروسی|ازدواج|طلاق|فیلیمو|فیلم.?نت|نماوا')
BLOCK=re.compile('نفتکش|سپاه|موشک|حمله نظامی|تنگه هرمز|غزه|انتخابات|نتانیاهو|کنست|انصارالله|جنگ|سفیر|دیپلمات|وزیر|رئیس.?جمهور|جاسوسی|تروریست|پایگاه نظامی|ناتو')
def read(p,default):
 try:return json.loads(p.read_text(encoding='utf-8'))
 except (OSError,ValueError):return default
def date(s):
 try:
  d=dt.datetime.fromisoformat(str(s).replace('Z','+00:00'))
  return d.replace(tzinfo=dt.timezone.utc) if d.tzinfo is None else d.astimezone(dt.timezone.utc)
 except (TypeError,ValueError):return None
def collect():
 out={}
 now=dt.datetime.now(dt.timezone.utc)
 for filename,kind in SOURCES:
  raw=read(ROOT/'data'/filename,[])
  rows=raw.get('items',[]) if isinstance(raw,dict) else raw
  if not isinstance(rows,list):continue
  for o in rows:
   if not isinstance(o,dict):continue
   title=str(o.get('headline_fa') or o.get('titleFa') or o.get('title') or '').strip()
   uid=str(o.get('id') or o.get('url') or '').strip()
   if not title or not uid:continue
   if kind not in ('featured','meshki') and not (o.get('bb_category') or MATCH.search(title)):continue
   if BLOCK.search(title) and not re.search('بازیگر|خواننده|هنرمند',title):continue
   stamp=date(o.get('published_at') or o.get('published') or o.get('last_seen'))
   if not stamp or not now-dt.timedelta(hours=72)<=stamp<=now+dt.timedelta(hours=1):continue
   if kind=='meshki':
    if not o.get('page') or not o.get('titleFa'):continue
    link='https://meshki.media/haber/'+urllib.parse.quote(uid,safe='')+'/'
    image=o.get('image')
   elif kind in ('featured','story'):
    link='https://nimania.github.io/badbadak/news/'+re.sub('[^A-Za-z0-9_-]','_',uid)+'/'
    image=o.get('image_url')
   else:
    link=o.get('url');image=o.get('image')
   if not isinstance(link,str) or not link.startswith('https://'):continue
   key=kind+':'+uid
   out[key]={'key':key,'title':title,'summary':str(o.get('summary_fa') or o.get('summaryFa') or o.get('summary') or ''),'link':link,'image':image,'date':stamp,'source':filename}
 return sorted(out.values(),key=lambda x:(x['date'],x['key']))
def call(token,method,values):
 req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,data=urllib.parse.urlencode(values).encode(),headers={'Content-Type':'application/x-www-form-urlencoded'})
 with urllib.request.urlopen(req,timeout=25) as resp:result=json.load(resp)
 if not result.get('ok'):raise RuntimeError(str(result.get('description')))
 return result['result']
CATEGORIES=[
 ('🎬 سینما و سرگرمی',r'سینما|سریال|فیلم|بازیگر|خواننده|کنسرت|هنرمند|فیلیمو|نماوا'),
 ('🍽 خوراک و سبک زندگی',r'غذا|آشپزی|رستوران|قهوه|شیرینی|خوراک'),
 ('✨ مد و زیبایی',r'استایل|فشن|پوشاک|لباس|آرایش|زیبایی|پوست'),
 ('🩺 سلامت',r'سلامت|پزشکی|بیماری|درمان'),
 ('✈️ سفر و گردشگری',r'گردشگری|سفر|هتل'),
 ('📱 فناوری',r'فناوری|تکنولوژی|گجت|آیفون'),
 ('🚨 حوادث',r'حادثه|تصادف|آتش.?سوزی|قتل'),
]
SOURCENAMES={'bartarinha-feed.json':'برترین‌ها','rokna-feed.json':'رکنا','7sobh-feed.json':'هفت صبح','meshki-news-feed.json':'مشکی','stories.json':'بادبادک','featured-news.json':'بادبادک'}
def clean_text(value):
 value=html.unescape(re.sub(r'<[^>]+>',' ',str(value or '')))
 return re.sub(r'\s+',' ',value).strip()
MEDIA_DOMAINS={
 'bartarinha-feed.json':('bartarinha.ir',),
 'rokna-feed.json':('rokna.net',),
 '7sobh-feed.json':('7sobh.com',),
 'meshki-news-feed.json':('meshki.media',),
 'featured-news.json':('pendar.io','nimania.github.io'),
 'stories.json':('pendar.io','nimania.github.io'),
}
def valid_source_media(url,source):
 if not isinstance(url,str):return False
 try:u=urllib.parse.urlparse(url);host=u.hostname or ''
 except ValueError:return False
 if u.scheme!='https' or u.username or u.password:return False
 try:
  if u.port not in (None,443):return False
 except ValueError:return False
 return any(host==d or host.endswith('.'+d) for d in MEDIA_DOMAINS.get(source,()))
def reviewed_media(original,packet):
 # Use only an editorially observed and cleared asset; feed thumbnails are not automatically relevant.
 if packet.get('media_reviewed') is True:
  media=packet.get('media')
  if not isinstance(media,list) or not 1<=len(media)<=10:return None
  if not all(isinstance(m,dict) and m.get('type') in ('photo','video') and valid_source_media(m.get('url'),original.get('source')) for m in media):return None
  return media
 if packet.get('image_approved') is True and valid_source_media(original.get('image'),original.get('source')):
  return [{'type':'photo','url':original['image']}]
 # Explicit text-only exception, never an automatic fallback for failed or missing media.
 if packet.get('text_only_approved') is True:return []
 return None
def editorial_pending(candidates, seen, plan):
 # Fail closed: only a ready editorial packet linked to the exact fresh source can pass.
 if not isinstance(plan,dict) or plan.get('schema_version')!=1 or not isinstance(plan.get('items'),dict):
  raise ValueError('Editorial queue missing or malformed; no raw posts sent')
 out=[]
 for original in candidates:
  key=original['key']
  if key in seen:continue
  packet=plan['items'].get(key)
  if not isinstance(packet,dict) or packet.get('status')!='ready':continue
  if packet.get('source_url')!=original['link']:continue
  title,summary=packet.get('title'),packet.get('summary')
  if not isinstance(title,str) or not isinstance(summary,str):continue
  title,summary=clean_text(title),clean_text(summary)
  if not 4<=len(title)<=170 or not 8<=len(summary)<=240 or title==clean_text(original['title']) or title==summary:continue
  media=reviewed_media(original,packet)
  if media is None:continue
  item=dict(original,title=title,summary=summary,media=media)
  if packet.get('image_approved') is not True:item['image']=None
  if packet.get('category') in [label for label,_ in CATEGORIES]+['🪁 تازه‌های بادبادک']:
   item['category']=packet['category']
  out.append(item)
 return out
def editorial_reissues(candidates, seen, plan):
 # Explicit one-time resend, separate from the immutable original publication receipt.
 rows=plan.get('reissues',{})
 if not isinstance(rows,dict):raise ValueError('Malformed reissue queue')
 originals={o['key']:o for o in candidates}
 out=[]
 for key,packet in rows.items():
  if not isinstance(key,str) or not key.startswith('reissue:') or key in seen:continue
  if not isinstance(packet,dict) or packet.get('status')!='ready':continue
  source_key=packet.get('source_key')
  original=originals.get(source_key)
  prior=seen.get(source_key)
  if original is None or not isinstance(prior,dict) or prior.get('message_id')!=packet.get('original_message_id'):continue
  usable=editorial_pending([original],{},{"schema_version":1,"items":{source_key:packet}})
  media=packet.get('media')
  if not usable or packet.get('media_reviewed') is not True or not isinstance(media,list) or len(media)!=2:continue
  if [m.get('type') for m in media if isinstance(m,dict)]!=['photo','video']:continue
  # The pilot uses two directly observed assets from the source article's media host.
  if original.get('source')!='bartarinha-feed.json':continue
  if not all(isinstance(m.get('url'),str) and urllib.parse.urlparse(m['url']).scheme=='https' and urllib.parse.urlparse(m['url']).hostname=='mcdn.bartarinha.ir' for m in media):continue
  item=dict(usable[0],key=key,source_key=source_key,original_message_id=prior['message_id'],media=media)
  out.append(item)
 return out
def fetch_media(url,limit,referer):
 req=urllib.request.Request(url,headers={'User-Agent':'Mozilla/5.0','Referer':referer})
 with urllib.request.urlopen(req,timeout=30) as resp:
  data=resp.read(limit+1)
 if not data or len(data)>limit:raise ValueError('Media size invalid')
 return data
def make_media(o):
 # Build one reviewed photo, one reviewed video, or a mixed album from the actual source.
 from PIL import Image
 assets=o['media']
 if not assets:raise ValueError('No reviewed media')
 files={};media=[];total=0
 for i,asset in enumerate(assets):
  kind=asset['type'];name='media'+str(i)
  if not valid_source_media(asset['url'],o.get('source')):raise ValueError('Media host mismatch')
  data=fetch_media(asset['url'],8*1024*1024 if kind=='photo' else 40*1024*1024,o['link'])
  if kind=='photo':
   buf=io.BytesIO()
   with Image.open(io.BytesIO(data)) as img:img.convert('RGB').save(buf,format='JPEG',quality=92)
   data=buf.getvalue();filename=name+'.jpg';mime='image/jpeg'
  else:
   if b'ftyp' not in data[:64]:raise ValueError('Expected MP4 video')
   filename=name+'.mp4';mime='video/mp4'
  total+=len(data)
  if total>64*1024*1024:raise ValueError('Media package too large')
  files[name]=(filename,mime,data)
  entry={'type':kind,'media':'attach://'+name}
  if kind=='video':entry['supports_streaming']=True
  if i==0:entry.update(caption=message(o),parse_mode='HTML')
  media.append(entry)
 if len(media)==1:
  kind=media[0]['type']
  values={'chat_id':'-1004451374854','caption':message(o),'parse_mode':'HTML','reply_markup':buttons(o)}
  if kind=='video':values['supports_streaming']='true'
  return ('sendPhoto' if kind=='photo' else 'sendVideo'),values,{kind:files['media0']}
 return 'sendMediaGroup',{'chat_id':'-1004451374854','media':json.dumps(media,ensure_ascii=False)},files
def call_multipart(token,method,values,files):
 boundary='badbadak-'+uuid.uuid4().hex
 chunks=[]
 for key,value in values.items():
  chunks.extend([('--'+boundary+'\r\nContent-Disposition: form-data; name="'+key+'"\r\n\r\n').encode(),str(value).encode(),b'\r\n'])
 for key,(filename,mime,data) in files.items():
  chunks.extend([('--'+boundary+'\r\nContent-Disposition: form-data; name="'+key+'"; filename="'+filename+'"\r\nContent-Type: '+mime+'\r\n\r\n').encode(),data,b'\r\n'])
 chunks.append(('--'+boundary+'--\r\n').encode())
 req=urllib.request.Request('https://api.telegram.org/bot'+token+'/'+method,data=b''.join(chunks),headers={'Content-Type':'multipart/form-data; boundary='+boundary})
 with urllib.request.urlopen(req,timeout=90) as resp:result=json.load(resp)
 if not result.get('ok'):raise RuntimeError('Telegram album rejected: '+str(result.get('description')))
 return result['result']
def category(title):
 for label,pattern in CATEGORIES:
  if re.search(pattern,title,re.IGNORECASE):return label
 return '🪁 تازه‌های بادبادک'
def message(o):
 title=clean_text(o['title'])[:170]
 summary=clean_text(o.get('summary',''))
 if summary and summary.casefold()==title.casefold():summary=''
 if len(summary)>240:
  cut=summary[:241].rsplit(' ',1)[0]
  summary=(cut or summary[:240]).rstrip(' ،؛.\u060c')+'…'
 parts=[o.get('category') or category(title),'<b>'+html.escape(title)+'</b>']
 if summary:parts.append(html.escape(summary))
 source=html.escape(SOURCENAMES.get(o.get('source'),'بادبادک'))
 parts.append('منبع: <a href="'+html.escape(o['link'],quote=True)+'">'+source+'</a>')
 parts.append('🪁 برای خبرهای دیدنی و تازه، <a href="'+CHANNEL_URL+'">بادبادک را دنبال کنید.</a>')
 return '\n\n'.join(parts)
def buttons(o):
 return json.dumps({'inline_keyboard':[[{'text':'🪁 دنبال‌کردن بادبادک','url':CHANNEL_URL}]]},ensure_ascii=False)
def main():
 parser=argparse.ArgumentParser()
 parser.add_argument('--test',action='store_true',help='Send one verification post to the Badbadak channel')
 parser.add_argument('--discover',action='store_true',help='Read a channel verification post from Telegram updates')
 args=parser.parse_args()
 if args.discover:
  token=os.getenv('NESHANIKERMAN_BOT_TOKEN','')
  if not token:sys.exit('Missing NESHANIKERMAN_BOT_TOKEN secret')
  me=call(token,'getMe',{})
  if me.get('username','').lower()!='neshanikermanbot':sys.exit('Wrong bot account')
  updates=call(token,'getUpdates',{'limit':100,'timeout':0,'allowed_updates':json.dumps(['channel_post'])})
  found=[]
  for update in updates:
   post=update.get('channel_post',{})
   chat=post.get('chat',{})
   body=post.get('text','')
   if 'آزمایش اتصال بادبادک' in body and chat.get('type')=='channel':
    found.append({'channel_id':chat.get('id'),'username':chat.get('username'),'title':chat.get('title')})
  print('Matching channel verification posts:',json.dumps(found,ensure_ascii=False))
  return
 if args.test:
  token=os.getenv('NESHANIKERMAN_BOT_TOKEN','')
  if not token:sys.exit('Missing NESHANIKERMAN_BOT_TOKEN secret')
  me=call(token,'getMe',{})
  if me.get('username','').lower()!='neshanikermanbot':sys.exit('Wrong bot account')
  member=call(token,'getChatMember',{'chat_id':'-1004451374854','user_id':me['id']})
  if member.get('status') not in ('administrator','creator') or (member.get('status')=='administrator' and not member.get('can_post_messages',False)):sys.exit('Bot needs permission to post')
  sent=call(token,'sendMessage',{'chat_id':'-1004451374854','text':'🪁 پیام آزمایشی بادبادک\n\nاتصال انتشار خودکار بادبادک به این کانال با موفقیت آزمایش شد.\n\n@badbadakmedia'})
  print('Telegram test sent; message_id:',sent['message_id'])
  return
 state=read(STATE,None)
 if STATE.exists() and (not isinstance(state,dict) or not isinstance(state.get('published'),dict)):
  sys.exit('Publication history unreadable; no posts sent')
 seen=state.get('published',{}) if isinstance(state,dict) else {}
 candidates=collect()
 if not STATE.exists():
  seen.update({x['key']:'bootstrap' for x in candidates})
  STATE.write_text(json.dumps({'published':seen},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
  print('Initialized without sending archived news:',len(candidates));return
 try:
  plan=read(EDITORIAL,None)
  pending=editorial_pending(candidates,seen,plan)+editorial_reissues(candidates,seen,plan)
 except ValueError as e:sys.exit(str(e))
 if not pending:print('No fresh editorial-approved items; raw items held');return
 token=os.getenv('NESHANIKERMAN_BOT_TOKEN','')
 if not token:sys.exit('Missing NESHANIKERMAN_BOT_TOKEN secret; no posts sent')
 me=call(token,'getMe',{})
 if me.get('username','').lower()!='neshanikermanbot':sys.exit('Wrong bot account; no posts sent')
 chat=call(token,'getChat',{'chat_id':'-1004451374854'})
 if chat.get('type')!='channel' or chat.get('username','').lower()!='badbadakmedia':sys.exit('Wrong destination channel; no posts sent')
 member=call(token,'getChatMember',{'chat_id':'-1004451374854','user_id':me['id']})
 if member.get('status') not in ('administrator','creator') or (member.get('status')=='administrator' and not member.get('can_post_messages',False)):sys.exit('Bot needs channel post permission')
 failures=0
 for o in pending[:8]:
  base={'chat_id':'-1004451374854','parse_mode':'HTML','reply_markup':buttons(o)}
  try:
   if o.get('media'):method,values,files=make_media(o)
   else:method,values,files='sendMessage',dict(base,text=message(o),disable_web_page_preview='true'),None
   # Reserve once before any outbound request, never retry an ambiguous post automatically.
   identity={k:o[k] for k in ('source_key','original_message_id') if k in o}
   identity.update(title=o['title'],category=o.get('category'),source_url=o['link'])
   seen[o['key']]=dict(identity,status='attempted',attempted_at=dt.datetime.now(dt.timezone.utc).isoformat())
   STATE.write_text(json.dumps({'published':seen},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
   result=call_multipart(token,method,values,files) if files else call(token,method,values)
   results=result if method=='sendMediaGroup' else [result]
   expected=[m['type'] for m in o.get('media',[])] or ['text']
   if not isinstance(results,list) or len(results)!=len(expected) or not all(isinstance(x,dict) and isinstance(x.get('message_id'),int) for x in results):
    raise ValueError('Incomplete Telegram response; read back before retry')
   delivered=['photo' if x.get('photo') else 'video' if x.get('video') else 'text' if x.get('text') else 'unknown' for x in results]
   seen[o['key']]=dict(identity,status='published',message_id=results[0]['message_id'],message_ids=[x['message_id'] for x in results],media_group_id=results[0].get('media_group_id'),media_types=delivered,posted_at=dt.datetime.now(dt.timezone.utc).isoformat())
   STATE.write_text(json.dumps({'published':seen},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
   if delivered!=expected:raise ValueError('Media type mismatch; review receipt before retry')
   print('Published',o['key']);time.sleep(1)
  except Exception as e:
   failures+=1;print('Failed',o['key'],str(e).replace(token,'[redacted]')[:200],file=sys.stderr)
 if failures:sys.exit(1)
if __name__=='__main__':main()
