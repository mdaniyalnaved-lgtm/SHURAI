"""Small, local descriptive analysis; no external code execution."""
from __future__ import annotations
import csv, math, statistics, json
from collections import Counter
from .policy import Denied, check_cancel, redact

def inspect_dataset(path, stop):
    if path.stat().st_size > 8_000_000:raise Denied("Dataset exceeds the 8 MB analysis limit.")
    if path.suffix.lower()==".csv":
        with path.open(encoding="utf-8-sig",errors="strict",newline="") as f:
            reader=csv.DictReader(f)
            if not reader.fieldnames or len(reader.fieldnames)>60:raise ValueError("CSV needs 1–60 columns.")
            columns=reader.fieldnames
            rows=[]
            for row in reader:
                check_cancel(stop)
                if len(rows)>=10000:break
                if None in row:raise ValueError("CSV row contains more fields than the header.")
                rows.append(row)
    elif path.suffix.lower()==".json":
        data=json.loads(path.read_text("utf-8"))
        if not isinstance(data,list) or any(not isinstance(r,dict) for r in data[:10000]):
            raise ValueError("JSON must be an array of record objects.")
        rows=data[:10000]
        columns=list(dict.fromkeys(k for row in rows for k in row))
        if len(columns)>60:raise ValueError("At most 60 columns.")
    elif path.suffix.lower()==".xlsx":
        from openpyxl import load_workbook
        import zipfile
        with zipfile.ZipFile(path) as z:
            if len(z.infolist())>2500 or sum(x.file_size for x in z.infolist())>32_000_000:raise Denied("Workbook exceeds expanded size limit.")
        wb=load_workbook(path,read_only=True,data_only=True,keep_links=False)
        try:
            ws=wb.active
            if (ws.max_column or 0)>60:raise ValueError("At most 60 columns.")
            it=ws.iter_rows(max_row=min(ws.max_row or 1,10001),max_col=min(ws.max_column or 1,60),values_only=True)
            columns=[str(c) if c is not None else f"Column {i+1}" for i,c in enumerate(next(it,()))]
            rows=[]
            for row in it:
                check_cancel(stop);rows.append(dict(zip(columns,row)))
        finally:wb.close()
    else:raise Denied("Supported datasets: CSV, JSON record arrays and XLSX.")
    if not columns or len(set(columns))!=len(columns):raise ValueError("Dataset must have unique column names.")
    result=[]
    for col in columns:
        check_cancel(stop)
        vals=[r.get(col) for r in rows]
        present=[v for v in vals if v is not None and v!=""]
        nums=[]
        for v in present:
            if type(v)==bool:continue
            try:
                num=float(v)
                if math.isfinite(num) and abs(num)<1e150:nums.append(num)
            except (ValueError,TypeError,OverflowError):pass
        item={"column":redact(col)[:120],"missing":len(vals)-len(present),"nonempty":len(present)}
        if present and len(nums)==len(present):
            item.update(type="numeric",minimum=min(nums),maximum=max(nums),mean=round(statistics.fmean(nums),6),median=statistics.median(nums))
        else:item.update(type="mixed/text",numeric_values=len(nums))
        result.append(item)
    return {"rows_analyzed":len(rows),"columns":result,"note":"Up to 10,000 rows; XLSX first sheet cached values only. No raw values or originals modified."}
