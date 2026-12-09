import sys; sys.path.insert(0, "/v/01_external_review/independent_review")
from lib import *
D = Data()
args = sys.argv[1:]
focus = None
for a in args:
    if len(a) == 42: focus = a.lower(); continue
    dump(D, a.lower(), focus)
