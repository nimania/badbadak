import datetime as dt
import unittest
from scripts.publish_telegram import editorial_pending, message

class EditorialGateTest(unittest.TestCase):
    def setUp(self):
        self.item={"key":"external:test","title":"تیتر خام خبر","summary":"متن خام منبع","link":"https://example.com/news","image":"https://cdn.bartarinha.ir/photo.jpg","date":dt.datetime.now(dt.timezone.utc),"source":"bartarinha-feed.json"}
        self.packet={"status":"ready","source_url":self.item["link"],"title":"تیتر تازه بادبادک","summary":"این متن بازنویسی شده و مستقل است.","category":"🪁 تازه‌های بادبادک","text_only_approved":True}
    def queue(self,packet=None):
        return {"schema_version":1,"items":{self.item["key"]:packet or self.packet}}
    def test_only_editorial_copy_and_no_unapproved_image(self):
        rows=editorial_pending([self.item],{},self.queue())
        self.assertEqual(len(rows),1)
        self.assertIsNone(rows[0]["image"])
        self.assertEqual(self.item["title"],"تیتر خام خبر")
        self.assertIn(self.packet["title"],message(rows[0]))
        self.assertIn(self.packet["summary"],message(rows[0]))
        self.assertNotIn(self.item["title"],message(rows[0]))
    def test_unreviewed_or_already_sent_held(self):
        self.assertEqual(editorial_pending([self.item],{},{"schema_version":1,"items":{}}),[])
        self.assertEqual(editorial_pending([self.item],{self.item["key"]:{"message_id":1}},self.queue()),[])
        self.assertEqual(editorial_pending([self.item],{},self.queue(dict(self.packet,status="draft"))),[])
    def test_link_mismatch_or_raw_copy_held(self):
        self.assertEqual(editorial_pending([self.item],{},self.queue(dict(self.packet,source_url="https://example.com/another"))),[])
        self.assertEqual(editorial_pending([self.item],{},self.queue(dict(self.packet,title=self.item["title"]))),[])
    def test_invalid_queue_fails_closed(self):
        for invalid in [None,{},{"schema_version":1,"items":[]}]:
            with self.assertRaises(ValueError):editorial_pending([self.item],{},invalid)
    def test_only_reviewed_photo_passes(self):
        rows=editorial_pending([self.item],{},self.queue(dict(self.packet,image_approved=True)))
        self.assertEqual(rows[0]["image"],self.item["image"])

if __name__=="__main__":
    unittest.main()
