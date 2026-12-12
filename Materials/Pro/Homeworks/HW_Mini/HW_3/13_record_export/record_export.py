# 13. Без копирования.

class Export:
    pass


class NamesExport(Export):
    def render(self, rows):
        selected = sorted((r for r in rows if r["published"]), key=lambda r: r["day"])
        return [row["name"] for row in selected]


class PairsExport(Export):
    def render(self, rows):
        selected = sorted((r for r in rows if r["published"]), key=lambda r: r["day"])
        return [(row["day"], row["name"]) for row in selected]

# Оставляйте только классы Export, NamesExport и PairsExport.
# Для запуска тестов: python -m pytest test.py.
