import sys; sys.path.insert(0, "/out")
from lib3 import *
D = Data()
for h in sys.argv[1:]:
    f = None
    if ":" in h: h, f = h.split(":")
    dump(D, h, focus=f, show_other=True)
