"""Member: a student or staff member who can borrow books."""
from settings import BORROWING_RULES


class Member:
    def __init__(self, member_id, name, contact, member_type, is_active=True):
        self.member_id = member_id
        self.name = name
        self.contact = contact
        self.member_type = member_type
        self.is_active = is_active

    def max_books(self):
        return BORROWING_RULES[self.member_type]["max_books"]

    def loan_days(self):
        return BORROWING_RULES[self.member_type]["loan_days"]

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

    @classmethod
    def from_dict(cls, data):
        return cls(data["member_id"], data["name"], data["contact"],
                   data["type"], data["is_active"])
