#!/bin/sh
# Build and execute one notebook: tools/run.sh 02_web_scraping
set -e
cd "$(dirname "$0")/.."
.venv/Scripts/python tools/build_notebook.py "src/$1.py" "notebooks/$1.ipynb"
cd notebooks
../.venv/Scripts/jupyter nbconvert --to notebook --execute --inplace "$1.ipynb" 2>&1 | grep -E "Error|Writing" || true
../.venv/Scripts/python -c "
import nbformat,sys;nb=nbformat.read('$1.ipynb',4)
for c in nb.cells:
  for o in c.get('outputs',[]):
    if o.get('name')=='stdout': print(o['text'][:900])
    if o.get('output_type')=='execute_result': print(o['data'].get('text/plain','')[:900])
    if o.get('output_type')=='error': print('ERROR',o['ename'],o['evalue'])"
