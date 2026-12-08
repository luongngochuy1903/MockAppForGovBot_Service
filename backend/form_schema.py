"""Single source of truth for the 10-step form.

The UI renders from this (served at /api/form-schema), the server validates from it, and
later phases (knowledge base, agents, formBridge) read the same definition.
"""
from . import options as O

OFFICIAL = "Đảng viên chính thức"
PATTERN_NAME = r"^[^\W\d_]+(?:[ .'\-][^\W\d_]+)*$"


def F(key, label, type="text", req=False, w=None, **kw):
    d = {"key": key, "label": label, "type": type, "required": bool(req)}
    if w:
        d["width"] = w
    d.update(kw)
    return d


def opts_by(field, mapping, default=None):
    return {"field": field, "map": mapping, "default": default or []}


def req_if(field, eq):
    return {"field": field, "eq": eq}


STEPS = [
    # 1 ------------------------------------------------------------------ basic info
    {"id": "basic", "title": "Thông tin cơ bản", "kind": "form",
     "groups": [
         {"h": None, "f": [F("member_type", "Loại đảng viên", "radio", True, options=O.MEMBER_TYPES)]},
         {"h": "Thông tin cá nhân", "f": [
             F("full_name", "01) Họ và tên khai sinh", "text", True, maxLength=100, pattern=PATTERN_NAME,
               patternMsg="Họ tên chỉ gồm chữ cái và khoảng trắng", minLen=2),
             F("dob", "02) Ngày sinh", "date", True, "half", notFuture=True, age={"min": 18, "max": 100}),
             F("gender", "03) Giới tính", "select", True, "half", options=O.GENDERS),
             F("cccd", "04) Số CCCD", "text", True, maxLength=12, inputmode="numeric", pattern=r"^\d{12}$",
               patternMsg="Số CCCD gồm đúng 12 chữ số"),
             F("phone", "Số điện thoại", "text", True, maxLength=10, inputmode="tel", pattern=r"^0\d{9}$",
               patternMsg="Số điện thoại gồm 10 chữ số, bắt đầu bằng 0"),
             F("ethnic", "Dân tộc", "select", False, options=O.ETHNIC),
         ]},
         {"h": "Thông tin Đảng", "f": [
             F("branch", "Chi bộ đang sinh hoạt", "select", True, options=O.BRANCHES),
             F("record_no", "Số lý lịch", "text", False, maxLength=20, pattern=r"^[0-9A-Za-z./\-]{1,20}$",
               patternMsg="Số lý lịch chỉ gồm chữ, số và . / -"),
             F("card_no", "Số thẻ đảng", "text", False, maxLength=12, inputmode="numeric", pattern=r"^\d{1,12}$",
               patternMsg="Số thẻ đảng chỉ gồm chữ số"),
             F("join_date", "Ngày vào Đảng", "date", True, "half", notFuture=True),
             F("official_date", "Ngày chính thức", "date", False, "half", notFuture=True,
               requiredIf=req_if("member_type", OFFICIAL)),
         ]},
         {"h": "05) Nơi đăng ký khai sinh", "f": [
             F("reg_country", "Quốc gia", "select", True, options=O.COUNTRIES),
             F("reg_province", "Tỉnh", "select", True, options=O.PROVINCES),
             F("reg_ward", "Xã/Phường", "select", True,
               optionsBy=opts_by("reg_province", O.WARDS, O.WARDS_DEFAULT)),
             F("reg_detail", "Địa chỉ chi tiết", "text", False, maxLength=200),
         ]},
         {"h": "Khác", "f": [
             F("religion", "09) Tôn giáo", "select", True, options=O.RELIGIONS),
             F("family_class", "10) Thành phần gia đình", "select", False, options=O.FAMILY_CLASS),
             F("job_group", "11) Nhóm nghề nghiệp", "select", True, options=O.JOB_GROUPS),
             F("job_now", "Nghề nghiệp hiện nay", "text", False, maxLength=150),
             F("party_pos_now", "Chức vụ đảng hiện nay", "select", False, options=O.PARTY_POSITIONS),
         ]},
     ],
     "rules": [
         {"kind": "gte", "field": "join_date", "other": "dob", "add_months": 216,
          "msg": "Ngày vào Đảng phải từ đủ 18 tuổi trở lên"},
         {"kind": "gte", "field": "official_date", "other": "join_date", "add_months": 12,
          "msg": "Ngày chính thức phải sau ngày vào Đảng ít nhất 12 tháng"},
     ]},
    # 2 ------------------------------------------------------------------ work history
    {"id": "work", "title": "Quá trình công tác", "kind": "list", "heading": "Quá trình công tác",
     "add": "Thêm mới quá trình công tác", "edit": "Chỉnh sửa quá trình công tác", "noun": "quá trình công tác",
     "fields": [
         F("country", "Quốc gia", "select", True, options=O.COUNTRIES),
         F("org", "Tên tổ chức", "text", True, maxLength=200),
         F("from", "Từ tháng/năm", "month", True, "half", notFuture=True),
         F("to", "Đến tháng/năm", "month", False, "half", notFuture=True),
         F("party_pos", "Chức vụ đảng", "select", False, options=O.PARTY_POSITIONS),
         F("party_conc", "Chức vụ đảng kiêm nhiệm", "text", False, maxLength=150),
         F("job", "Chức danh, chức vụ, nghề nghiệp khác", "textarea", False, maxLength=500),
         F("note", "Ghi chú", "textarea", False, maxLength=500),
     ],
     "rules": [{"kind": "gte", "field": "to", "other": "from", "msg": "Thời điểm kết thúc phải sau thời điểm bắt đầu"}],
     "card": {"title": "{org}", "lines": ["Thời gian: {from|my} - {to|my}", "Chức vụ Đảng: {party_pos}",
                                           "Chức danh, chức vụ, nghề nghiệp khác: {job}"]}},
    # 3 ------------------------------------------------------------------ training
    {"id": "train", "title": "Đào tạo bồi dưỡng", "kind": "list", "heading": "Đào tạo bồi dưỡng",
     "add": "Thêm mới quá trình đào tạo", "edit": "Cập nhật quá trình đào tạo", "noun": "quá trình đào tạo",
     "fields": [
         F("kind", "Phân loại đào tạo bồi dưỡng", "select", True, options=O.TRAIN_KINDS),
         F("from", "Từ tháng/năm", "month", True, "half", notFuture=True),
         F("to", "Đến tháng/năm", "month", True, "half", notFuture=True),
         F("level", "Trình độ", "select", True, options=O.TRAIN_LEVELS),
         F("cur", "Cập nhật trình độ hiện nay", "check"),
         F("country", "Nước đào tạo", "select", True, options=O.COUNTRIES),
         F("major", "Chuyên ngành", "text", False, maxLength=150),
     ],
     "rules": [{"kind": "gte", "field": "to", "other": "from", "msg": "Thời điểm kết thúc phải sau thời điểm bắt đầu"}],
     "card": {"title": "{level}", "lines": ["Thời gian: {from|my} - {to|my}", "Chuyên ngành: {major}"]}},
    # 4 ------------------------------------------------------------------ badges
    {"id": "badge", "title": "Huy hiệu đảng", "kind": "list", "heading": "Huy hiệu Đảng",
     "add": "Thêm mới huy hiệu Đảng", "edit": "Chỉnh sửa huy hiệu Đảng", "noun": "huy hiệu Đảng",
     "fields": [
         F("kind", "Loại huy hiệu", "select", True, options=O.BADGES),
         F("no", "Số huy hiệu", "text", True, maxLength=20, pattern=r"^[0-9A-Za-z\-]{3,20}$",
           patternMsg="Số huy hiệu gồm 3-20 ký tự chữ, số hoặc dấu -"),
         F("year", "Năm", "text", True, maxLength=4, inputmode="numeric", yearRange=True),
     ],
     "card": {"title": "{kind}", "lines": ["Số huy hiệu: {no}", "Năm: {year}"]}},
    # 5 ------------------------------------------------------------------ awards / discipline
    {"id": "award", "title": "Khen thưởng kỷ luật", "kind": "list", "heading": "Khen thưởng, kỷ luật",
     "add": "Thêm mới khen thưởng, kỷ luật", "edit": "Chỉnh sửa khen thưởng, kỷ luật",
     "noun": "khen thưởng, kỷ luật",
     "fields": [
         F("kind", "Loại", "select", True, options=O.AWARD_KINDS),
         F("form", "Hình thức", "select", True, optionsBy=opts_by("kind", O.AWARD_FORMS)),
         F("year", "Năm", "text", True, maxLength=4, inputmode="numeric", yearRange=True),
         F("content", "Nội dung", "textarea", False, maxLength=500),
     ],
     "card": {"title": "{form}", "lines": ["{kind} · {year}", "{content}"]}},
    # 6 ------------------------------------------------------------------ historical traits (form)
    {"id": "history", "title": "Đặc điểm lịch sử", "kind": "form",
     "groups": [{"h": "Đặc điểm lịch sử", "f": [
         F("arrested", "Bị bắt, bị tù (thời gian, nơi bị bắt, khai báo)", "textarea", False, maxLength=1000),
         F("old_regime", "Làm việc trong chế độ cũ", "textarea", False, maxLength=1000),
         F("quit_party", "Xin ra khỏi đảng, xóa tên (dd/mm/yyyy hoặc mm/yyyy)", "text", False, maxLength=10,
           pattern=r"^(?:\d{2}/)?\d{2}/\d{4}$", patternMsg="Nhập theo dạng dd/mm/yyyy hoặc mm/yyyy"),
     ]}]},
    # 7 ------------------------------------------------------------------ travel abroad
    {"id": "travel", "title": "Đi nước ngoài", "kind": "list", "heading": "Đi nước ngoài",
     "add": "Thêm mới đi nước ngoài", "edit": "Chỉnh sửa đi nước ngoài", "noun": "đi nước ngoài",
     "fields": [
         F("country", "Quốc gia", "select", True, options=[c for c in O.COUNTRIES if c != "Việt Nam"]),
         F("from", "Từ tháng/năm", "month", True, "half", notFuture=True),
         F("to", "Đến tháng/năm", "month", True, "half", notFuture=True),
         F("purpose", "Mục đích", "text", False, maxLength=200),
     ],
     "rules": [{"kind": "gte", "field": "to", "other": "from", "msg": "Thời điểm kết thúc phải sau thời điểm bắt đầu"}],
     "card": {"title": "Đi nước {country}", "lines": ["Thời gian: {from|my} - {to|my}", "Mục đích: {purpose}"]}},
    # 8 ------------------------------------------------------------------ family
    {"id": "family", "title": "Quan hệ gia đình", "kind": "list", "heading": "Bản thân",
     "add": "Thêm mới quan hệ gia đình", "edit": "Chỉnh sửa quan hệ gia đình", "noun": "quan hệ gia đình",
     "fields": [
         F("rel", "Quan hệ", "select", True, options=O.RELATIONS),
         F("name", "Họ và tên", "text", True, maxLength=100, pattern=PATTERN_NAME,
           patternMsg="Họ tên chỉ gồm chữ cái và khoảng trắng", minLen=2),
         F("yob", "Năm sinh", "text", False, maxLength=4, inputmode="numeric", yearRange=True),
         F("job", "Nghề nghiệp", "text", False, maxLength=150),
     ],
     "card": {"title": "{rel}", "lines": ["👤 {name}"]}},
    # 9 ------------------------------------------------------------------ economy (form)
    {"id": "economy", "title": "Hoàn cảnh kinh tế", "kind": "form",
     "groups": [{"h": "Hoàn cảnh kinh tế", "f": [
         F("house", "Nhà ở", "select", False, options=O.HOUSE_TYPES),
         F("land", "Diện tích đất ở (m²)", "text", False, maxLength=10, inputmode="decimal",
           pattern=r"^\d+(\.\d+)?$", patternMsg="Chỉ nhập số (ví dụ 120 hoặc 85.5)"),
         F("income", "Thu nhập bình quân (đồng/năm)", "text", False, maxLength=15, inputmode="numeric",
           pattern=r"^\d+$", patternMsg="Chỉ nhập chữ số, không có dấu chấm hoặc phẩy"),
     ]}]},
    # 10 ----------------------------------------------------------------- social accounts
    {"id": "social", "title": "Tài khoản mạng xã hội", "kind": "list", "heading": "Tài khoản mạng xã hội",
     "add": "Thêm mới tài khoản mạng xã hội", "edit": "Cập nhật tài khoản mạng xã hội",
     "noun": "tài khoản mạng xã hội",
     "fields": [
         F("kind", "Loại mạng xã hội", "select", True, options=O.SOCIAL_KINDS),
         F("acc", "Tên tài khoản", "text", True, maxLength=100),
         F("url", "Đường dẫn", "text", False, maxLength=300, pattern=r"^https?://\S+$",
           patternMsg="Đường dẫn phải bắt đầu bằng http:// hoặc https://"),
     ],
     "card": {"title": "{kind}", "lines": ["Tên tài khoản: {acc}"]}},
]

STEP_BY_ID = {s["id"]: s for s in STEPS}
LIST_IDS = [s["id"] for s in STEPS if s["kind"] == "list"]
FORM_STEPS = [s for s in STEPS if s["kind"] == "form"]


def step_fields(step):
    if step["kind"] == "form":
        return [f for g in step["groups"] for f in g["f"]]
    return step["fields"]


FORM_FIELDS = {f["key"]: f for s in FORM_STEPS for f in step_fields(s)}


def option_list(field, data):
    if "options" in field:
        return field["options"]
    ob = field.get("optionsBy")
    if ob:
        return ob["map"].get(data.get(ob["field"]) or "", ob["default"])
    return []


def is_required(field, data):
    if field.get("required"):
        return True
    ri = field.get("requiredIf")
    return bool(ri and data.get(ri["field"]) == ri["eq"])


SCHEMA = {"version": 1, "steps": STEPS}
