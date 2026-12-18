import datetime as dt
import io,json,unittest
from unittest.mock import patch
from PIL import Image
from scripts.publish_telegram import editorial_pending, message, buttons, make_media, CHANNEL_URL
class FutureStyleTest(unittest.TestCase):
 def setUp(self):
  self.o={'key':'external:b','title':'تیتر خام خبر','summary':'متن منبع','link':'https://www.bartarinha.ir/fa/tiny/news-1','source':'bartarinha-feed.json','image':'https://cdn.bartarinha.ir/photo.jpg','date':dt.datetime.now(dt.timezone.utc)}
  self.p={'status':'ready','source_url':self.o['link'],'title':'تیتر اختصاصی بادبادک','summary':'توضیح مستقل تحریریه بادبادک','media_reviewed':True,'media':[{'type':'photo','url':'https://mcdn.bartarinha.ir/ao/example.webp'},{'type':'video','url':'https://mcdn.bartarinha.ir/d/example/1.mp4'}]}
 def rows(self,p):
  return editorial_pending([self.o],{},{"schema_version":1,"items":{self.o['key']:p}})
 def test_missing_or_unreviewed_media_is_held(self):
  self.assertEqual(self.rows(dict(self.p,media_reviewed=False)),[])
  self.assertEqual(self.rows(dict(self.p,media=[{'type':'photo','url':'https://unrelated.example/image.jpg'}])),[])
  self.assertEqual(self.rows(dict(self.p,media=[])),[])
 def test_explicit_text_exception(self):
  self.assertEqual(self.rows(dict(self.p,media_reviewed=False,text_only_approved=True))[0]['media'],[])
 def test_follow_cta_and_source_reference(self):
  o=self.rows(self.p)[0];m=message(o)
  self.assertIn(CHANNEL_URL,m);self.assertIn(self.o['link'],m)
  self.assertIn('بادبادک را دنبال کنید',m)
  self.assertEqual(json.loads(buttons(o))['inline_keyboard'][0][0]['url'],CHANNEL_URL)
  self.assertNotIn('خواندن خبر',m)
 def test_video_photo_album_and_single_media(self):
  pic=io.BytesIO();Image.new('RGB',(16,16),'white').save(pic,format='WEBP')
  video=b'\x00\x00\x00\x18ftypisom'
  o=self.rows(self.p)[0]
  with patch('scripts.publish_telegram.fetch_media',side_effect=[pic.getvalue(),video]):
   method,values,files=make_media(o)
   self.assertEqual(method,'sendMediaGroup')
   self.assertEqual([x['type'] for x in json.loads(values['media'])],['photo','video'])
   self.assertIn(CHANNEL_URL,json.loads(values['media'])[0]['caption'])
   self.assertTrue(files['media0'][2].startswith(b'\xff\xd8'))
  with patch('scripts.publish_telegram.fetch_media',return_value=video):
   method,values,files=make_media(dict(o,media=[o['media'][1]]))
   self.assertEqual(method,'sendVideo');self.assertIn('video',files)
   self.assertIn(CHANNEL_URL,values['caption'])
if __name__=='__main__':unittest.main()
