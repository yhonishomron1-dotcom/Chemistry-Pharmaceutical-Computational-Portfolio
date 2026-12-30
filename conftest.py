import sys, pathlib
for p in pathlib.Path(__file__).parent.glob("Project_*/src"):
    sys.path.insert(0, str(p))
