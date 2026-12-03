"""Turn a percent-format Python source (cells split by '# %%') into a Jupyter notebook.

Usage: python tools/build_notebook.py src/01_data_collection_api.py notebooks/01_data_collection_api.ipynb
A cell that starts with '# %% [markdown]' becomes markdown; its lines lose the leading '# '.
"""
import sys
import nbformat

src, out = sys.argv[1], sys.argv[2]
text = open(src, encoding="utf-8").read()
cells = []
for chunk in text.split("# %%")[1:]:
    header, _, body = chunk.partition("\n")
    body = body.strip("\n")
    if header.strip().startswith("[markdown]"):
        lines = [l[2:] if l.startswith("# ") else l.lstrip("#") for l in body.splitlines()]
        cells.append(nbformat.v4.new_markdown_cell("\n".join(lines)))
    elif body:
        cells.append(nbformat.v4.new_code_cell(body))
nb = nbformat.v4.new_notebook(cells=cells)
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbformat.write(nb, out)
print(f"{out}: {len(cells)} cells")
