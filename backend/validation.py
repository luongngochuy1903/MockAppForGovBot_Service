"""Server-side validation driven by form_schema.

* validate_fields(..., partial=True)  -> format errors only   (used when saving a draft)
* validate_fields(..., partial=False) -> + required fields    (used for list records and submit)
* validate_update(...)                -> every step of an update, as a flat error list
"""
import calendar
import re
from datetime import date

from . import form_schema as FS

REQUIRED_MSG = "Trường bắt buộc nhập"


def _empty(v) -> bool:
    return v is None or v == "" or v is False or v == []


def _parse(v, kind):
    try:
        parts = [int(x) for x in str(v).split("-")]
        if kind == "month":
            return date(parts[0], parts[1], 1) if len(parts) == 2 else None
        return date(parts[0], parts[1], parts[2]) if len(parts) == 3 else None
    except Exception:
        return None


def _add_months(d: date, n: int) -> date:
    total = d.year * 12 + d.month - 1 + n
    y, m = divmod(total, 12)
    m += 1
    return date(y, m, min(d.day, calendar.monthrange(y, m)[1]))


def _age(born: date, today: date) -> int:
    return today.year - born.year - ((today.month, today.day) < (born.month, born.day))


def check_value(f, v, data, today=None):
    """Format check of one non-empty value. Returns an error message or None."""
    today = today or date.today()
    t = f["type"]
    if t in ("select", "radio"):
        if v not in FS.option_list(f, data):
            return "Giá trị không nằm trong danh sách lựa chọn"
        return None
    if t == "check":
        return None
    if t == "multi":
        if not isinstance(v, list) or any(x not in f.get("options", []) for x in v):
            return "Giá trị không nằm trong danh sách lựa chọn"
        return None
    v = str(v).strip()
    if t in ("date", "month"):
        d = _parse(v, t)
        if not d:
            return "Ngày không hợp lệ" if t == "date" else "Tháng/năm không hợp lệ"
        if f.get("notFuture") and d > today:
            return "Không được lớn hơn ngày hiện tại"
        if "age" in f:
            a = _age(d, today)
            if a < f["age"]["min"] or a > f["age"]["max"]:
                return f"Tuổi phải từ {f['age']['min']} đến {f['age']['max']}"
        return None
    if f.get("minLen") and len(v) < f["minLen"]:
        return f"Nhập tối thiểu {f['minLen']} ký tự"
    if f.get("maxLength") and len(v) > f["maxLength"]:
        return f"Nhập tối đa {f['maxLength']} ký tự"
    if f.get("yearRange"):
        if not re.fullmatch(r"\d{4}", v) or not (1900 <= int(v) <= today.year):
            return f"Năm phải từ 1900 đến {today.year}"
    if f.get("pattern") and not re.fullmatch(f["pattern"], v):
        return f.get("patternMsg", "Định dạng không hợp lệ")
    return None


def validate_fields(fields, data, partial, rules=None, today=None):
    errs = {}
    for f in fields:
        v = data.get(f["key"])
        if _empty(v):
            if not partial and FS.is_required(f, data) and f["type"] != "check":
                errs[f["key"]] = REQUIRED_MSG
            continue
        msg = check_value(f, v, data, today)
        if msg:
            errs[f["key"]] = msg
    kinds = {f["key"]: f["type"] for f in fields}
    for r in rules or []:
        k, o = r["field"], r["other"]
        if k in errs or o in errs or _empty(data.get(k)) or _empty(data.get(o)):
            continue
        a, b = _parse(data[k], kinds.get(k, "date")), _parse(data[o], kinds.get(o, "date"))
        if not a or not b:
            continue
        if r["kind"] == "gte" and a < _add_months(b, r.get("add_months", 0)):
            errs[k] = r["msg"]
    return errs


def validate_basic_patch(patch: dict, merged: dict):
    """Format errors for the keys in `patch` only (draft save)."""
    out = {}
    for st in FS.FORM_STEPS:
        if any(f["key"] in patch for f in FS.step_fields(st)):
            errs = validate_fields(FS.step_fields(st), merged, True, st.get("rules"))
            out.update(errs)
    return out


def validate_record(section: str, rec: dict):
    st = FS.STEP_BY_ID[section]
    return validate_fields(st["fields"], rec, False, st.get("rules"))


def validate_update(data: dict, records: dict):
    """-> [{step, section, index, key, message}] over the whole update."""
    out = []
    for i, st in enumerate(FS.STEPS):
        if st["kind"] == "form":
            errs = validate_fields(FS.step_fields(st), data, False, st.get("rules"))
            out += [{"step": i, "section": st["id"], "index": None, "key": k, "message": m}
                    for k, m in errs.items()]
        else:
            for n, rec in enumerate(records.get(st["id"], [])):
                errs = validate_fields(st["fields"], rec, False, st.get("rules"))
                out += [{"step": i, "section": st["id"], "index": n, "key": k, "message": m}
                        for k, m in errs.items()]
    return out
