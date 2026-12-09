"""Crop diseases and pests from the book (PROPOSED, 2 Dec 2026). See app/problem_rules.py."""
from pydantic import BaseModel


class MedicineOut(BaseModel):
    option: str
    name_ne: str
    name_en: str | None = None
    dose_as_printed: str
    amount: str | None = None
    unit: str | None = None
    per_litres: str | None = None
    when_as_printed: str | None = None
    registered: str
    list_pages: str | None = None
    who_class: str | None = None
    hazard: str | None = None          # worst WHO class: Ia, Ib, II, III, U
    hazard_level: str | None = None    # extreme, high, moderate, slight, unlikely
    held: bool = False                 # only the admin sees a held medicine
    page: str
    check_note: str | None = None


class ProblemOut(BaseModel):
    id: str                            # 'tomato-T1'
    crop: str
    ref: str
    kind: str                          # disease | pest
    name_ne: str
    name_en: str | None = None
    symptoms_ne: str | None = None
    symptoms_en: str | None = None
    cause_en: str | None = None
    damage_en: str | None = None
    care_ne: str | None = None
    care_en: str | None = None
    biological_ne: str | None = None
    page: str
    pdf_page: str | None = None
    source: str
    book_table: str | None = None
    check_note: str | None = None
    medicines: list[MedicineOut]
    verified: bool = False
    published: bool = False


class ProblemPage(BaseModel):
    items: list[ProblemOut]
    note: str


class ProblemPublishIn(BaseModel):
    published: bool
    verified: bool | None = None


class LoadBookIn(BaseModel):
    update: bool = False               # also replace changed rows (they become unchecked drafts again)


class LoadBookOut(BaseModel):
    added: int
    replaced: int
    unchanged: int
    changed_not_replaced: int
    errors: list[dict]
