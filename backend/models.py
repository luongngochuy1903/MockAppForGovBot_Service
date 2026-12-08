from datetime import datetime
from typing import Optional

from pydantic import NaiveDatetime
from sqlmodel import JSON, Column, Field, SQLModel


def now() -> datetime:
    return datetime.now().replace(microsecond=0)


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str = Field(index=True, unique=True)
    password_hash: str
    full_name: str = ""
    role: str = "member"        # member | secretary (Bí thư / Chi ủy)
    official_data: dict = Field(default_factory=dict, sa_column=Column(JSON))      # approved profile
    official_records: dict = Field(default_factory=dict, sa_column=Column(JSON))   # {section: [rec,...]}


class Update(SQLModel, table=True):
    """One 'phiếu cập nhật' (draft -> pending -> approved/rejected)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    status: str = "draft"
    data: dict = Field(default_factory=dict, sa_column=Column(JSON))
    created_at: NaiveDatetime = Field(default_factory=now)
    updated_at: NaiveDatetime = Field(default_factory=now)
    submitted_at: Optional[NaiveDatetime] = None


class Record(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    update_id: int = Field(foreign_key="update.id", index=True)
    section: str = Field(index=True)
    position: int = 0
    data: dict = Field(default_factory=dict, sa_column=Column(JSON))


class Event(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    update_id: int = Field(foreign_key="update.id", index=True)
    at: NaiveDatetime = Field(default_factory=now)
    action: str
    note: str = ""


class Meeting(SQLModel, table=True):
    """A branch meeting (sinh hoạt chi bộ). status: planned -> ongoing -> ended."""
    id: Optional[int] = Field(default=None, primary_key=True)
    kind: str = "Thường kỳ"
    title: str
    place: str = ""
    start_at: NaiveDatetime
    end_at: NaiveDatetime
    content: str = ""
    preparer: str = ""
    branch: str = ""
    docs: list = Field(default_factory=list, sa_column=Column(JSON))
    status: str = "planned"
    conclusion: str = ""
    report: Optional[dict] = Field(default=None, sa_column=Column(JSON))
    created_by: Optional[int] = Field(default=None, foreign_key="user.id")


class Attendance(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    meeting_id: int = Field(foreign_key="meeting.id", index=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    status: str                     # present | absent
    reason: str = ""
    at: NaiveDatetime = Field(default_factory=now)


class Resolution(SQLModel, table=True):
    """Học tập nghị quyết. Status (planned/ongoing/ended) is derived from start_at/end_at."""
    id: Optional[int] = Field(default=None, primary_key=True)
    title: str
    place: str = ""
    kind: str = "Nội bộ"
    start_at: NaiveDatetime
    end_at: NaiveDatetime
    content: str = ""
    docs: list = Field(default_factory=list, sa_column=Column(JSON))   # [{name, kind: pdf|doc|xlsx, size}]
    video_url: str = ""


class ResolutionDone(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    resolution_id: int = Field(foreign_key="resolution.id", index=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    at: NaiveDatetime = Field(default_factory=now)


class Fee(SQLModel, table=True):
    """One month of Party dues (Đảng phí) owed by a member."""
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(foreign_key="user.id", index=True)
    month: str                                  # YYYY-MM
    amount: int                                 # VND
    status: str = "unpaid"                      # unpaid | paid
    paid_at: Optional[NaiveDatetime] = None


class Invoice(SQLModel, table=True):
    """A QR payment request for a set of fees. payer may differ from payee (Nộp hộ)."""
    id: Optional[int] = Field(default=None, primary_key=True)
    code: str = Field(index=True)
    payer_id: int = Field(foreign_key="user.id", index=True)
    payee_id: int = Field(foreign_key="user.id")
    fee_ids: list = Field(default_factory=list, sa_column=Column(JSON))
    amount: int = 0
    status: str = "pending"                     # pending | paid | expired | cancelled
    created_at: NaiveDatetime = Field(default_factory=now)
    expires_at: NaiveDatetime
    paid_at: Optional[NaiveDatetime] = None
