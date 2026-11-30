import hashlib, math, struct, tempfile, unittest, wave
from pathlib import Path
from prepare_profiles import STYLES, prepare, inspect, compatible, sha

class PrepareProfilesTests(unittest.TestCase):
    def test_four_synthetic_references_are_copied_and_originals_preserved(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); source=root/"source"; source.mkdir(); dest=root/"prepared"
            for style in STYLES:
                with wave.open(str(source/(style+".wav")),"wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
                    frames=b"".join(struct.pack("<h",int(1000*math.sin(2*math.pi*220*i/24000))) for i in range(24000))
                    w.writeframes(frames)
            before={p.name:sha(p) for p in source.glob("*.wav")}
            result=prepare(source,dest)
            self.assertEqual(len(result),4)
            self.assertTrue(all(r["action"]=="copied_without_conversion" for r in result))
            self.assertEqual(before,{p.name:sha(p) for p in source.glob("*.wav")})
            self.assertTrue(all(compatible(inspect(p)) for p in dest.glob("*.wav")))
    def test_existing_destination_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); source=root/"source"; source.mkdir(); dest=root/"dest"; dest.mkdir()
            with self.assertRaises(ValueError): prepare(source,dest)

    def test_official_drive_names_and_ambiguity_guard(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td); source=root/"source"; source.mkdir()
            for style in STYLES:
                with wave.open(str(source/("Almiah_"+style+".wav")),"wb") as w:
                    w.setnchannels(1); w.setsampwidth(2); w.setframerate(24000)
                    w.writeframes(b"\\x00\\x00"*24000)
            result=prepare(source,root/"ready")
            self.assertEqual([r["output_name"] for r in result],[s+".wav" for s in STYLES])
            self.assertTrue(all(r["source_sha256"]==r["output_sha256"] for r in result))
            (source/"natural.wav").write_bytes(b"ambiguous")
            with self.assertRaises(ValueError):
                prepare(source,root/"ambiguous")

if __name__=="__main__": unittest.main()
