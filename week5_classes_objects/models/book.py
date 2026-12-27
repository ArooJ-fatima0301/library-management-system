"""Book: one title in the catalogue and the copies the library owns."""
from validation import is_valid_quantity


class Book:
    def __init__(self, isbn, title, author, category, total_copies, available_copies=None):
        self.isbn = isbn
        self.title = title
        self.author = author
        self.category = category
        self._total_copies = total_copies
        self._available_copies = (total_copies if available_copies is None
                                  else available_copies)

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
        return True

    def return_copy(self):
        if self._available_copies >= self._total_copies:
            return False
        self._available_copies += 1
        return True

    def update_details(self, title, author, category):
        self.title = title
        self.author = author
        self.category = category

    def set_total_copies(self, new_total):
        """Keep the borrowed count unchanged when adjusting valid stock totals."""
        if not is_valid_quantity(new_total):
            return False
        on_loan = self.copies_on_loan()
        if new_total < on_loan:
            return False
        self._total_copies = new_total
        self._available_copies = new_total - on_loan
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
        return cls(data["isbn"], data["title"], data["author"], data["category"],
                   data["total_copies"], data["available_copies"])
