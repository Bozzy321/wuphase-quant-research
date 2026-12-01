# DI-001 dispatcher: the notebook cell is always exec(open('di_run.py').read()); this file names the step to run.
exec(open('wp_io.py').read())
for _f, _v, _n in DI_STEPS:
    run(_f, _v, _n)
