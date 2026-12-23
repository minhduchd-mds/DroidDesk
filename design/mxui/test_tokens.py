import unittest,generate
class T(unittest.TestCase):
    def test_contrast(self):self.assertEqual(generate.check(),[])
    def test_generated_current(self):
        for p,s in generate.outputs().items():self.assertEqual(p.read_text("utf-8"),s,str(p))
    def test_ui_code_follows_standard(self):
        import mxui_lint,pathlib
        root=pathlib.Path(__file__).resolve().parents[2]
        found=mxui_lint.run(root/"DroidDesk"/"app"/"src"/"main"/"java"/"com"/"droiddesk"/"workspace",root/"pc-connect")
        self.assertEqual([],[f"{f.rule} {f.path.name}:{f.line} {f.text}" for f in found])
if __name__=="__main__":unittest.main()
