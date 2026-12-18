import datetime as dt
import unittest
from scripts.publish_telegram import editorial_reissues
class ReissuesTest(unittest.TestCase):
 def setUp(self):
  self.o={'key':'external:b','title':'تیتر خام خبر','summary':'متن منبع','link':'https://www.bartarinha.ir/fa/tiny/news-1','source':'bartarinha-feed.json','image':'https://example.com/photo','date':dt.datetime.now(dt.timezone.utc)}
  self.p={'status':'ready','source_key':'external:b','original_message_id':855,'source_url':self.o['link'],'title':'تیتر اختصاصی بادبادک','summary':'توضیح مستقل تحریریه بادبادک','media_reviewed':True,'media':[{'type':'photo','url':'https://mcdn.bartarinha.ir/ao/example.webp'},{'type':'video','url':'https://mcdn.bartarinha.ir/d/example/1.mp4'}]}
  self.seen={'external:b':{'message_id':855}}
 def plan(self,p=None):
  return {'reissues':{'reissue:test':p or self.p}}
 def test_one_time_only_and_original_id(self):
  r=editorial_reissues([self.o],self.seen,self.plan())
  self.assertEqual(len(r),1);self.assertEqual(r[0]['key'],'reissue:test')
  self.assertEqual(self.seen,{'external:b':{'message_id':855}})
  self.assertEqual(editorial_reissues([self.o],dict(self.seen,**{'reissue:test':{'status':'attempted'}}),self.plan()),[])
  self.assertEqual(editorial_reissues([self.o],{},self.plan()),[])
  self.assertEqual(editorial_reissues([self.o],self.seen,self.plan(dict(self.p,original_message_id=854))),[])
 def test_wrong_media_or_unreviewed_never_sent(self):
  self.assertEqual(editorial_reissues([self.o],self.seen,self.plan(dict(self.p,media_reviewed=False))),[])
  self.assertEqual(editorial_reissues([self.o],self.seen,self.plan(dict(self.p,media=[{'type':'photo','url':'https://example.com/image.jpg'},self.p['media'][1]]))),[])
  self.assertEqual(editorial_reissues([self.o],self.seen,self.plan(dict(self.p,source_url='https://example.com/other'))),[])
if __name__=='__main__':unittest.main()
