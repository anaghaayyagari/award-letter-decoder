"""Decode one letter from the command line.   python demo.py data/letters/letter_01.txt [--mock]"""
import sys, json
from datetime import date
from pathlib import Path
from decoder import run_letter

path = Path(sys.argv[1]); text = path.read_text()
if "--mock" in sys.argv:
    from mock_client import MockClient; client = MockClient(path.parent); lid = int(path.stem.split("_")[1])
else:
    from decoder import GeminiClient; client = GeminiClient(); lid = None
r = run_letter(client, text, lid, date.today())
print("OUTCOME:", r["outcome"]); print("\nSTUDENT SEES:\n" + r["student_message"])
print("\nACTIONS (simulated):", json.dumps(r["actions"], indent=2))
