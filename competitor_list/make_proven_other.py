"""Writes data/competitors/proven_other.json: the "Other stores" of proven shops, several links deep.
The owner counts these as proven competitors too (they share Facebook pages with a proven shop).
No script needs this file any more (sheet_state.py works it out from the sheet); it is kept for a look at the list."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sheet_state import read_rows, proven_sets

core, other = proven_sets(read_rows())
os.makedirs("data/competitors", exist_ok=True)
json.dump(sorted(other), open("data/competitors/proven_other.json", "w"))
print(len(core), "proven shops,", len(other), "other stores of proven shops")
