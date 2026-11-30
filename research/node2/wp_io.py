# Research Node 2 output channel: QC strips notebook outputs on sync, so each study writes its text output into a small
# .py file in the project folder (read back through the QC files API). No data, only printed result tables.
def save(name, text):
    with open(name + ".py", "w") as fh:
        fh.write("OUT = " + repr(text) + "\n")
    with open(name + ".txt", "w") as fh:
        fh.write(text)
    print(text)
