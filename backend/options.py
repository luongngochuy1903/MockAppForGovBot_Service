"""Dropdown option lists (generated mock data - replace with official catalogues later)."""

COUNTRIES = [
    "Việt Nam", "Lào", "Campuchia", "Thái Lan", "Myanmar", "Malaysia", "Singapore", "Indonesia",
    "Philippines", "Brunei", "Trung Quốc", "Nhật Bản", "Hàn Quốc", "Ấn Độ", "Nga", "Belarus",
    "Cuba", "Pháp", "Đức", "Anh", "Ý", "Tây Ban Nha", "Ba Lan", "Cộng hòa Séc", "Hungary",
    "Bulgaria", "Romania", "Hoa Kỳ", "Canada", "Úc", "New Zealand", "Brazil", "Nam Phi",
    "Ai Cập", "Thổ Nhĩ Kỳ", "Các Tiểu vương quốc Ả Rập Thống nhất", "Khác",
]

# 34 provincial units (after the 2025 reorganisation) - mock data
PROVINCES = [
    "Thành phố Hà Nội", "Thành phố Huế", "Thành phố Hải Phòng", "Thành phố Đà Nẵng",
    "Thành phố Hồ Chí Minh", "Thành phố Cần Thơ", "Tỉnh Lai Châu", "Tỉnh Điện Biên",
    "Tỉnh Sơn La", "Tỉnh Lạng Sơn", "Tỉnh Quảng Ninh", "Tỉnh Thanh Hóa", "Tỉnh Nghệ An",
    "Tỉnh Hà Tĩnh", "Tỉnh Cao Bằng", "Tỉnh Tuyên Quang", "Tỉnh Lào Cai", "Tỉnh Thái Nguyên",
    "Tỉnh Phú Thọ", "Tỉnh Bắc Ninh", "Tỉnh Hưng Yên", "Tỉnh Ninh Bình", "Tỉnh Quảng Trị",
    "Tỉnh Quảng Ngãi", "Tỉnh Gia Lai", "Tỉnh Khánh Hòa", "Tỉnh Lâm Đồng", "Tỉnh Đắk Lắk",
    "Tỉnh Đồng Nai", "Tỉnh Tây Ninh", "Tỉnh Vĩnh Long", "Tỉnh Đồng Tháp", "Tỉnh Cà Mau",
    "Tỉnh An Giang",
]

# Wards are only generated for a few provinces; every other province falls back to "Khác".
WARDS = {
    "Thành phố Hà Nội": ["Phường Long Biên", "Phường Cầu Giấy", "Phường Ba Đình", "Phường Hoàn Kiếm",
                         "Phường Đống Đa", "Phường Hà Đông", "Xã Đông Anh", "Xã Sóc Sơn", "Khác"],
    "Thành phố Hồ Chí Minh": ["Phường Bến Nghé", "Phường Bến Thành", "Phường Sài Gòn", "Phường Thủ Đức",
                              "Phường Tân Bình", "Xã Củ Chi", "Xã Hóc Môn", "Khác"],
    "Thành phố Đà Nẵng": ["Phường Hải Châu", "Phường Thanh Khê", "Phường Sơn Trà", "Phường Ngũ Hành Sơn",
                          "Xã Hòa Vang", "Khác"],
    "Thành phố Hải Phòng": ["Phường Hồng Bàng", "Phường Lê Chân", "Phường Ngô Quyền", "Xã An Dương", "Khác"],
    "Tỉnh Sơn La": ["Phường Chiềng Cơi", "Xã Mường La", "Xã Mai Sơn", "Xã Mộc Châu", "Khác"],
}
WARDS_DEFAULT = ["Khác"]

ETHNIC = [
    "Kinh", "Tày", "Thái", "Hoa", "Khmer", "Mường", "Nùng", "H'Mông", "Dao", "Gia Rai", "Ê Đê",
    "Ba Na", "Xơ Đăng", "Sán Chay", "Cơ Ho", "Chăm", "Sán Dìu", "Hrê", "Mnông", "Ra Glai", "Xtiêng",
    "Bru - Vân Kiều", "Thổ", "Giáy", "Cơ Tu", "Gié Triêng", "Mạ", "Khơ Mú", "Co", "Tà Ôi", "Chơ Ro",
    "Kháng", "Xinh Mun", "Hà Nhì", "Chu Ru", "Lào", "La Chí", "La Ha", "Phù Lá", "La Hủ", "Lự",
    "Lô Lô", "Chứt", "Mảng", "Pà Thẻn", "Co Lao", "Cống", "Bố Y", "Si La", "Pu Péo", "Brâu",
    "Ơ Đu", "Rơ Măm", "Ngái", "Khác",
]

RELIGIONS = ["Không", "Phật giáo", "Công giáo", "Tin lành", "Cao đài", "Hòa hảo", "Hồi giáo", "Khác"]
FAMILY_CLASS = ["Công nhân", "Nông dân", "Trí thức", "Tiểu thương", "Cán bộ, công chức", "Khác"]
JOB_GROUPS = [
    "Công nhân, nhân viên phục vụ cơ quan", "Cán bộ, công chức, viên chức", "Nông dân",
    "Lực lượng vũ trang", "Doanh nhân", "Lao động tự do", "Học sinh, sinh viên", "Hưu trí", "Khác",
]
PARTY_POSITIONS = [
    "Đảng viên", "Bí thư", "Phó bí thư", "Chi ủy viên", "Ủy viên ban thường vụ",
    "Ủy viên ban chấp hành", "Ủy viên ủy ban kiểm tra",
]
BRANCHES = [
    "12. Chi bộ Tiểu khu 1", "13. Chi bộ Tiểu khu 2", "14. Chi bộ Tiểu khu 3", "15. Chi bộ Cơ quan",
    "16. Chi bộ Trường học", "17. Chi bộ Trạm y tế", "18. Chi bộ Công an xã", "19. Chi bộ Quân sự",
]
TRAIN_KINDS = ["Đào tạo lý luận chính trị", "Đào tạo chuyên môn", "Bồi dưỡng nghiệp vụ",
               "Bồi dưỡng quốc phòng - an ninh", "Đào tạo ngoại ngữ", "Tin học"]
TRAIN_LEVELS = ["Sơ cấp", "Trung cấp", "Cao cấp", "Cao đẳng", "Cử nhân", "Đại học", "Thạc sĩ", "Tiến sĩ"]
BADGES = [f"{n} năm tuổi Đảng" for n in (30, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90)]
AWARD_KINDS = ["Khen thưởng", "Kỷ luật"]
AWARD_FORMS = {
    "Khen thưởng": ["Giấy khen", "Bằng khen", "Chiến sĩ thi đua cơ sở", "Chiến sĩ thi đua cấp tỉnh",
                    "Huân chương Lao động", "Huân chương Độc lập", "Huy chương", "Khác"],
    "Kỷ luật": ["Khiển trách", "Cảnh cáo", "Cách chức", "Khai trừ"],
}
RELATIONS = [
    "Cha đẻ", "Mẹ đẻ", "Cha vợ/chồng", "Mẹ vợ/chồng", "Vợ", "Chồng", "Con đẻ", "Con nuôi",
    "Anh/chị/em ruột", "Khác",
]
HOUSE_TYPES = ["Nhà riêng", "Nhà thuê", "Nhà tập thể", "Nhà ở xã hội", "Ở nhờ"]
SOCIAL_KINDS = ["Facebook", "Zalo", "TikTok", "YouTube", "Instagram", "Telegram", "X (Twitter)"]
GENDERS = ["Nam", "Nữ"]
MEMBER_TYPES = ["Đảng viên chính thức", "Đảng viên dự bị"]
