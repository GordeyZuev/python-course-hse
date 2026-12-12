import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from record_export import Export, NamesExport, PairsExport


def test_existing_formats():
    rows = [dict(day=2, name="Б", published=True),
            dict(day=1, name="скрыта", published=False),
            dict(day=1, name="Я", published=True),
            dict(day=1, name="А", published=True)]
    original = [row.copy() for row in rows]
    assert NamesExport().render(rows) == ["Я", "А", "Б"]
    assert PairsExport().render(rows) == [(1, "Я"), (1, "А"), (2, "Б")]
    assert rows == original
    assert NamesExport().render([]) == []


def test_one_algorithm_for_new_format():
    assert NamesExport.render is Export.render
    assert PairsExport.render is Export.render
    assert issubclass(NamesExport, Export) and issubclass(PairsExport, Export)
    visited = []
    class DaysExport(Export):
        def format_row(self, row):
            visited.append(row["name"])
            return row["day"]

    rows = [dict(day=3, name="В", published=True),
            dict(day=2, name="Б", published=False),
            dict(day=1, name="А", published=True)]
    assert DaysExport().render(rows) == [1, 3]
    assert visited == ["А", "В"]


def test_existing_formats_delegate_each_row():
    class UpperNames(NamesExport):
        def format_row(self, row):
            return super().format_row(row).upper()

    class NameFirstPairs(PairsExport):
        def format_row(self, row):
            day, name = super().format_row(row)
            return name, day

    rows = [dict(day=2, name="Эфир", published=True)]
    assert UpperNames().render(rows) == ["ЭФИР"]
    assert NameFirstPairs().render(rows) == [("Эфир", 2)]


def test_one_result_per_published_row():
    rows = [dict(day=1, name="Анонс", published=True) for _ in range(2)]
    assert NamesExport().render(rows) == ["Анонс", "Анонс"]
    assert PairsExport().render(rows) == [(1, "Анонс"), (1, "Анонс")]
    assert NamesExport().render([dict(day=1, name="Черновик", published=False)]) == []


def test_repeated_export_and_format_results():
    class MetadataExport(Export):
        def format_row(self, row):
            return {"day": row["day"]}

    export = MetadataExport()
    rows = [dict(day=10, name="Эфир", published=True),
            dict(day=2, name="Анонс", published=True)]
    assert export.render(rows) == [{"day": 2}, {"day": 10}]
    rows[0]["published"] = False
    assert export.render(rows) == [{"day": 2}]
    assert export.render([]) == []


def test_empty_format_results_are_kept():
    class EditorExport(Export):
        def format_row(self, row):
            return row["editor"]

    rows = [dict(day=1, published=True, name="Анонс", editor=editor)
            for editor in ["", None, "Ира"]]
    assert EditorExport().render(rows) == ["", None, "Ира"]


def test_empty_and_untrimmed_names_are_preserved():
    rows = [
        {"day": 2, "name": "  Анонс\n", "published": True},
        {"day": 1, "name": "", "published": True},
        {"day": 1, "name": "Черновик", "published": False},
    ]
    original = [row.copy() for row in rows]
    assert NamesExport().render(rows) == ["", "  Анонс\n"], (
        "Отбирайте записи по published, не очищайте и не отбрасывайте названия"
    )
    assert PairsExport().render(rows) == [(1, ""), (2, "  Анонс\n")]
    assert rows == original


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
    from _run_tests import run_tests

    run_tests(globals())
