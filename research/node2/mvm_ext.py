# Runs mvm.py with the CE-003 R1 candidates added (Track B, project 40226658): CE-M1-R1 71ba983d119089f209f74994c69e3d16
# (4,124 orders) and CE-M3-R1 6c822e19e4226466cada5cfaa68792a5 (4,923 orders), both USD 1M. Same code and definitions.
MVM_EXTRA = {"M1R1": (40226658, "71ba983d119089f209f74994c69e3d16", 4124, 1_000_000),
             "M3R1": (40226658, "6c822e19e4226466cada5cfaa68792a5", 4923, 1_000_000)}
exec(open("mvm.py").read())
