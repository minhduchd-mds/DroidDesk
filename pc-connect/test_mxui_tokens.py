"""Token MXUI: bản Tk phải khớp tệp token sinh tự động và đủ tương phản (không cần tkinter)."""
import unittest
import mxui_tokens as mx
def _lum(h):
    c=[int(h[i:i+2],16)/255 for i in (1,3,5)]
    c=[x/12.92 if x<=.03928 else ((x+.055)/1.055)**2.4 for x in c]
    return .2126*c[0]+.7152*c[1]+.0722*c[2]
def _ratio(a,b):
    x,y=sorted((_lum(a),_lum(b)),reverse=True);return (x+.05)/(y+.05)
class MxuiTokens(unittest.TestCase):
    def test_contrast(self):
        for fg,bg in (("TEXT","BG"),("TEXT","SURFACE"),("MUTED","SURFACE"),("ON_BRAND","BRAND"),("ON_ACCENT","ACCENT")):
            self.assertGreaterEqual(_ratio(getattr(mx,fg),getattr(mx,bg)),4.5,(fg,bg))
    def test_radius_scale(self):
        self.assertEqual(sorted(k for k in mx.RADIUS if k!="pill"),sorted(["xs","sm","md","lg","xl"]))
if __name__=="__main__":unittest.main()
