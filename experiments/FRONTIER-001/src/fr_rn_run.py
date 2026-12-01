# FRONTIER-001 research-node dispatcher: the notebook cell (fr001.ipynb) is exec(open('fr_rn_run.py').read()).
from AlgorithmImports import *
if "qb" not in globals():
    qb = QuantBook()
exec(open("wp_data.py").read())
exec(open("wp_io.py").read())
run("fr_rn.py", "FR_OUT", "o_fr001")
