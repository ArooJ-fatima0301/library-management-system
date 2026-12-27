"""Member: an abstract base class and its two concrete kinds.

Callers only use the Member interface (max_books, loan_days, ...). They never
need to ask which kind of member they have, because each subclass answers
the same questions in its own way. This is polymorphism.
"""
from abc import ABC, abstractmethod

from settings import BORROWING_RULES


class Member(ABC):
    """What every member has and can do."""

    @property
    def member_type(self):
        """Keep the serialized type consistent with the concrete member class."""
        return type(self).MEMBER_TYPE

    def __init__(self, member_id, name, contact, is_active=True):
        self.member_id = member_id
        self.name = name
        self.contact = contact
        self.is_active = is_active

    @abstractmethod
    def max_books(self):
        """How many books this member may hold at the same time."""

    @abstractmethod
    def loan_days(self):
        """How many days this member may keep a book."""

    def deactivate(self):
        self.is_active = False

    def update_details(self, name, contact):
        self.name = name
        self.contact = contact

    def to_dict(self):
        return {
            "member_id": self.member_id,
            "name": self.name,
            "contact": self.contact,
            "type": self.member_type,
            "is_active": self.is_active,
        }


class StudentMember(Member):
    MEMBER_TYPE = "student"

    def max_books(self):
        return BORROWING_RULES["student"]["max_books"]

    def loan_days(self):
        return BORROWING_RULES["student"]["loan_days"]


class StaffMember(Member):
    MEMBER_TYPE = "staff"

    def max_books(self):
        return BORROWING_RULES["staff"]["max_books"]

    def loan_days(self):
        return BORROWING_RULES["staff"]["loan_days"]


MEMBER_CLASSES = {
    StudentMember.MEMBER_TYPE: StudentMember,
    StaffMember.MEMBER_TYPE: StaffMember,
}


def create_member(member_type, member_id, name, contact, is_active=True):
    """Build the right kind of member for a member type such as 'student'."""
    return MEMBER_CLASSES[member_type](member_id, name, contact, is_active)


def member_from_dict(data):
    return create_member(data["type"], data["member_id"], data["name"],
                         data["contact"], data["is_active"])
