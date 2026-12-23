"""Bảng lệnh MXUI: lọc không phân biệt dấu tiếng Việt (logic thuần, kiểm thử không cần Tk)."""
import unicodedata
def fold(text):
    s=unicodedata.normalize("NFD",str(text)).replace("đ","d").replace("Đ","D").replace("-","")
    return "".join(c for c in s if not unicodedata.combining(c)).lower()
def filter_commands(query,commands):
    """commands: list[dict] có khóa label, keywords. Trả về các lệnh khớp mọi từ trong truy vấn."""
    terms=fold(query).split()
    out=[]
    for c in commands:
        hay=fold(c["label"]+" "+c.get("keywords",""))
        if all(t in hay for t in terms):out.append(c)
    return out
