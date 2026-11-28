import ast
D = "/home/claude/work/m1v11"
parts = ["p0_head.py", "p1_helpers.py", "p2_universe.py", "p3_states.py", "p4_record.py", "p5_analysis.py", "p6_dynamics.py", "p7_main.py"]
out = "\n\n".join(open(f"{D}/{p}").read().rstrip() + "\n" for p in parts)
ast.parse(out)
path = "/home/claude/work/wuphase_m001_v1_1.py"
open(path, "w").write(out)
print(path, len(out), "chars;", out.count("\n"), "lines; longest line", max(len(l) for l in out.split("\n")))
