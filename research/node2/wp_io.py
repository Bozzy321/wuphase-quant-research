# Research Node 2 output channel. QC strips notebook outputs on sync and files written by the kernel do not sync back,
# so each study pushes its printed text (result tables only, no price data) into a small project file through the
# research environment's own QC api object, then it is read through the QC files API.
PID_OUT = 40208954
def save(name, text):
    body = "OUT = " + repr(text) + "\n"
    r = api.add_project_file(PID_OUT, name + ".py", body)
    if not r.success:
        r = api.update_project_file_content(PID_OUT, name + ".py", body)
    print(name, "saved", r.success, len(text))
