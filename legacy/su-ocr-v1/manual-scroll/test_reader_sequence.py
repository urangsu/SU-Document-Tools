"""Tests only manual user-driven screen-change watching. Never sends input."""
import queue
import time
import unittest
from PIL import Image
from reader_sequence import ReaderSequence
from window_capture import Capture

class FakeAcrobat:
    def __init__(self, pages=3):
        self.page=0
        self.pages=pages
        self.active=True
        self.captures=0
        self.title='Annual Report - Adobe Acrobat Reader DC'
        self.navigation_calls=0
    def is_active(self):
        return self.active
    def capture(self):
        self.captures+=1
        img=Image.new('RGB',(128,128),((self.page+1)*55, 15, 30))
        return Capture(img,self.title)
    def next_page(self):
        raise AssertionError('SU OCR must not turn pages; user controls scrolling')

class ManualSequenceTests(unittest.TestCase):
    def make(self, pages=3):
        q=queue.Queue()
        fake=FakeAcrobat(pages)
        seq=ReaderSequence(q,fake,sample_delay=.025,stable_samples=3,ack_timeout=.6,limit=10)
        seq.start()
        return seq,q,fake
    def next_event(self,q,types=('sequence_capture',),timeout=1.8):
        deadline=time.monotonic()+timeout
        while time.monotonic()<deadline:
            try: ev=q.get(timeout=.12)
            except queue.Empty: continue
            if ev[0] in types: return ev
        raise AssertionError('No event '+str(types))
    def close(self,seq):
        seq.stop();seq._thread.join(1)
        self.assertFalse(seq._thread.is_alive())
    def test_manual_three_screens_and_dedup(self):
        s,q,f=self.make()
        try:
            for p in (0,1,2):
                f.page=p
                ev=self.next_event(q)
                self.assertEqual(ev[1].image.getpixel((0,0))[0],(p+1)*55)
                ev[1].image.close()
                s.confirm(True)
                time.sleep(.09)
                self.assertFalse(any(x[0]=='sequence_capture' for x in list(q.queue)))
            self.assertEqual(f.navigation_calls,0)
        finally: self.close(s)
    def test_inactive_foreground_skips(self):
        s,q,f=self.make()
        try:
            f.active=False
            time.sleep(.17)
            self.assertFalse(any(x[0]=='sequence_capture' for x in list(q.queue)))
            f.active=True
            e=self.next_event(q)
            e[1].image.close();s.confirm(True)
        finally:self.close(s)
    def test_error_stops_not_continue(self):
        s,q,f=self.make()
        try:
            e=self.next_event(q)
            e[1].image.close();s.confirm(False)
            e=self.next_event(q,('sequence_error',))
            self.assertIn('실패',e[1])
        finally:self.close(s)
    def test_document_switch_fails(self):
        s,q,f=self.make()
        try:
            e=self.next_event(q);e[1].image.close();s.confirm(True)
            f.title='Other Document - Adobe Acrobat Reader DC'
            self.next_event(q,('sequence_error',))
        finally:self.close(s)
    def test_stop_while_ocr_waiting(self):
        s,q,f=self.make()
        e=self.next_event(q);e[1].image.close()
        self.close(s)
    def test_same_screen_repeat_after_focus_toggle(self):
        s,q,f=self.make()
        try:
            e=self.next_event(q);e[1].image.close();s.confirm(True)
            f.active=False;time.sleep(.08);f.active=True;time.sleep(.23)
            self.assertFalse(any(x[0]=='sequence_capture' for x in list(q.queue)))
        finally:self.close(s)

if __name__=='__main__':unittest.main()
