"""Book: one title in the catalogue and the copies the library owns."""
from validation import (allowed_total, is_nonnegative_int, is_valid_quantity,
                        require_record, require_text)

_UNSET = object()


class Book:
    def __init__(self, isbn, title, author, category, total_copies,
                 available_copies=_UNSET, *, _historical=False):
        require_text("isbn", isbn)
        if not is_valid_quantity(total_copies):
            raise ValueError("Total copies must be a positive integer.")
        if not _historical and not allowed_total(total_copies):
            raise ValueError("Total copies exceed the inventory limit.")
        if available_copies is _UNSET:
            available_copies = total_copies
        if not is_nonnegative_int(available_copies) or available_copies > total_copies:
            raise ValueError("Available copies must be between zero and total copies.")
        self.update_details(title, author, category)
        self._isbn = isbn
        self._total_copies = total_copies
        self._available_copies = available_copies

    @property
    def isbn(self):
        return self._isbn

    @property
    def title(self):
        return self._title

    @title.setter
    def title(self, value):
        require_text("title", value)
        self._title = value

    @property
    def author(self):
        return self._author

    @author.setter
    def author(self, value):
        require_text("author", value)
        self._author = value

    @property
    def category(self):
        return self._category

    @category.setter
    def category(self, value):
        require_text("category", value)
        self._category = value

    # Callers use inventory methods to change these read-only counts.
    @property
    def total_copies(self):
        return self._total_copies

    @property
    def available_copies(self):
        return self._available_copies

    def copies_on_loan(self):
        return self._total_copies - self._available_copies

    def is_available(self):
        return self._available_copies > 0

    def take_copy(self):
        """Take one copy off the shelf. Return False if no copy is available."""
        if not self.is_available():
            return False
        self._available_copies -= 1
        assert 0 <= self._available_copies <= self._total_copies
        return True

    def return_copy(self):
        if self._available_copies >= self._total_copies:
            return False
        self._available_copies += 1
        return True

    def update_details(self, title, author, category):
        require_text("title", title)
        require_text("author", author)
        require_text("category", category)
        self._title, self._author, self._category = title, author, category

    def set_total_copies(self, new_total):
        """Keep the borrowed count unchanged when adjusting valid stock totals."""
        if not allowed_total(new_total, self.total_copies):
            return False
        on_loan = self.copies_on_loan()
        if new_total < on_loan:
            return False
        self._total_copies = new_total
        self._available_copies = new_total - on_loan
        assert self.copies_on_loan() == on_loan
        return True

    def matches(self, keyword):
        """True if the keyword appears in the title, author, category or ISBN."""
        fields = [self.title, self.author, self.category, self.isbn]
        return any(keyword in field.lower() for field in fields)

    def to_dict(self):
        return {
            "isbn": self.isbn,
            "title": self.title,
            "author": self.author,
            "category": self.category,
            "total_copies": self._total_copies,
            "available_copies": self._available_copies,
        }

    @classmethod
    def from_dict(cls, data):
        require_record(data, "book", ("isbn", "title", "author", "category",
                                      "total_copies", "available_copies"))
        return cls(data["isbn"], data["title"], data["author"], data["category"],
                   data["total_copies"], data["available_copies"], _historical=True)
