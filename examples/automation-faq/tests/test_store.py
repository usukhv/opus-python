"""The text helpers, the hashing embedder and the FAQ store, offline."""

from __future__ import annotations

import math

import pytest

from app.embeddings import HashingEmbedder
from app.faq import HOLD_MESSAGE, Settings, asks_for_a_person, decide
from app.store import VectorStore, load_faq
from app.text import normalize, sms_segments

SETTINGS = Settings()


@pytest.fixture(scope="module")
def store() -> VectorStore:
    return VectorStore(load_faq(), HashingEmbedder())


def test_normalize_drops_marks_and_folds_the_mongolian_letters() -> None:
    assert normalize("Хүргэлт  ӨДӨР!") == normalize("хургэлт одор")
    assert normalize("Café, déjà-vu?") == "cafe deja vu"
    assert normalize("QPay-ээр төлөх үү?") == "qpay ээр толох уу"
    assert normalize("Үнэ: 5,000₮") == "унэ 5 000"


def test_hashing_embedder_is_deterministic_and_of_unit_length() -> None:
    embedder = HashingEmbedder()
    first, second = embedder.embed(["Хүргэлт хэд хоног вэ?", "Хүргэлт хэд хоног вэ?"])
    assert first == second
    assert len(first) == 512
    assert math.isclose(sum(x * x for x in first), 1.0)
    [only_particles] = embedder.embed(["вэ уу?"])
    assert set(only_particles) == {0.0}


@pytest.mark.parametrize(
    ("question", "entry"),
    [
        ("Хүргэлт хэд хоног вэ?", "delivery_time"),
        ("Хургэлт хэдэн хоногт ирэх вэ", "delivery_time"),  # typed without the marks of ү
        ("Дархан руу явуулж болох уу", "delivery_countryside"),
        ("Do you deliver to Erdenet?", "delivery_countryside"),
        ("Хургэлтийн тулбур", "delivery_price"),
        ("Хүргэлтийн төлбөөр хэд вэ", "delivery_price"),  # a typo
        ("QPay-ээр төлж болно уу", "payment"),
        ("Мөнгө буцааж өгөх үү", "returns"),
        ("Дэлгүүрийн хаяг", "address"),
        ("Хаана байдаг вэ", "address"),
        ("Миний захиалга хэзээ ирэх вэ", "order_status"),
        ("When do you open?", "hours"),
        ("бөөний үнэ", "wholesale"),
    ],
)
def test_paraphrases_find_their_entry_above_the_threshold(store: VectorStore, question: str, entry: str) -> None:
    hit, why = decide(store, question, SETTINGS)
    assert hit is not None, why
    assert hit.entry.id == entry


@pytest.mark.parametrize(
    "question",
    ["Цаг агаар ямар байна", "Та хэдэн настай вэ", "iPhone 17 байгаа юу", "Кино хэдэн цагт эхлэх вэ", "Баярлалаа"],
)
def test_unrelated_questions_fall_below_the_threshold(store: VectorStore, question: str) -> None:
    hit, _ = decide(store, question, SETTINGS)
    assert hit is None


def test_a_question_two_entries_fit_goes_to_a_person(store: VectorStore) -> None:
    # "хонг" (a typo of хоног) leaves delivery time and delivery price about equal.
    hit, why = decide(store, "Хүргэлт хэд хонг вэ", SETTINGS)
    assert hit is None
    assert "too close" in why


def test_asks_for_a_person_on_whole_words_and_stems() -> None:
    assert asks_for_a_person("Хүнтэй ярьмаар байна")
    assert asks_for_a_person("Ажилтан холбоно уу")
    assert asks_for_a_person("Can I talk to a human?")
    assert not asks_for_a_person("Хүнсний бараа байгаа юу?")  # хүнс is food, not a person
    assert not asks_for_a_person("Ажилладаг цаг хэд вэ?")


def test_sms_segments_by_encoding_and_the_part_boundaries() -> None:
    assert sms_segments("Hello") == sms_segments("Hello")
    assert sms_segments("a" * 160).segments == 1
    assert sms_segments("a" * 161).segments == 2  # 153 per part
    assert sms_segments("a" * 306).segments == 2
    assert sms_segments("a" * 307).segments == 3
    assert sms_segments("{" * 80).characters == 160  # the extension table counts two
    cyrillic = sms_segments("ж" * 70)
    assert (cyrillic.encoding, cyrillic.segments) == ("ucs2", 1)
    assert sms_segments("ж" * 71).segments == 2  # 67 per part
    assert sms_segments("ж" * 134).segments == 2
    assert sms_segments("ж" * 135).segments == 3
    assert sms_segments("Price 5000₮").encoding == "ucs2"  # one character outside GSM-7 is enough


def test_every_sms_answer_and_the_hold_message_fit_one_segment() -> None:
    for entry in load_faq():
        assert entry.sms is not None, entry.id
        assert sms_segments(entry.sms).segments == 1, (entry.id, len(entry.sms))
        assert sms_segments(entry.answer).segments > 1, entry.id  # else the short answer is not needed
    assert sms_segments(HOLD_MESSAGE).segments == 1
