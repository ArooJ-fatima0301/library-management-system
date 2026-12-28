import pytest

from models.member import Member, StaffMember, StudentMember, create_member, member_from_dict


def test_member_is_abstract():
    with pytest.raises(TypeError):
        Member("s", "Sam", "1")


@pytest.mark.parametrize("kind, cls, limit, days", [
    ("student", StudentMember, 3, 14), ("staff", StaffMember, 5, 30),
])
def test_factory_policy_and_round_trip(kind, cls, limit, days):
    person = create_member(kind, "m", "N", "1")
    assert isinstance(person, cls)
    assert (person.member_type, person.max_books(), person.loan_days()) == (kind, limit, days)
    person.update_details("New", "2")
    person.deactivate()
    saved = member_from_dict(person.to_dict())
    assert type(saved) is cls
    assert (saved.name, saved.contact, saved.is_active) == ("New", "2", False)


@pytest.mark.parametrize("status", [1, 0, "active", None])
def test_strict_status(status):
    with pytest.raises(TypeError):
        StudentMember("s", "N", "1", status)


@pytest.mark.parametrize("args", [("", "N", "1"), ("s", "", "1"), ("s", "N", None)])
def test_required_member_fields(args):
    with pytest.raises(ValueError):
        StaffMember(*args)


def test_unknown_type():
    with pytest.raises(ValueError):
        create_member("guest", "m", "N", "1")


@pytest.mark.parametrize("field", ["member_id", "member_type", "name", "contact", "is_active"])
def test_protected_member_fields(student, field):
    with pytest.raises(AttributeError):
        setattr(student, field, "other")
