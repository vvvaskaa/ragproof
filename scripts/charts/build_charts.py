"""Build every chart of the article as SVG, in three languages, from data/metrics.json.

Usage: python scripts/charts/build_charts.py
No third-party packages. Every plotted number is read from metrics.json; only labels live here.
Every chart is drawn twice: 720 units wide for the page and the PDF, 380 for phones (labels above the bars).
"""

from __future__ import annotations

import json
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DATA = json.loads((ROOT / "data" / "metrics.json").read_text(encoding="utf-8"))
OUT = ROOT / "assets" / "charts"
LANGS = ("en", "es", "ru")

INK, INK2, INK3 = "#1c1c1a", "#4a4945", "#6f6c65"
GRID, SURFACE = "#e4e2dc", "#ffffff"
BLUE, ORANGE, VIOLET, MUTED = "#2f62a8", "#c2701c", "#7a4a9e", "#b9b6ae"
FONT = "Onest, 'Segoe UI', Arial, sans-serif"
WIDE, NARROW = 720, 380
WIDTH = WIDE  # switched to NARROW while the phone versions are drawn


def number(value: float, lang: str, digits: int = 0) -> str:
    """Format a number the way the language writes it."""
    text = f"{value:,.{digits}f}"
    if lang == "en":
        return text
    whole, _, fraction = text.partition(".")
    if lang == "es":
        # Spanish usage: no separator in four-digit numbers.
        whole = whole.replace(",", "") if len(whole.replace(",", "")) == 4 else whole.replace(",", ".")
    else:
        whole = whole.replace(",", "\u00a0")
    return f"{whole},{fraction}" if fraction else whole


def money(value: float, lang: str) -> str:
    return f"${number(value, lang, 2)}" if lang == "en" else f"{number(value, lang, 2)}\u00a0$"


class Svg:
    def __init__(self, height: int, title: str, description: str) -> None:
        self.height = height
        self.title = title
        self.description = description
        self.parts: list[str] = []

    def text(self, x: float, y: float, value: str, *, size: float = 13, fill: str = INK2,
             anchor: str = "start", weight: int = 400) -> None:
        self.parts.append(
            f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
            f'text-anchor="{anchor}" font-weight="{weight}">{escape(value)}</text>'
        )

    def line(self, x1: float, y1: float, x2: float, y2: float, *, stroke: str = GRID,
             width: float = 1, dash: str = "") -> None:
        extra = f' stroke-dasharray="{dash}"' if dash else ""
        self.parts.append(
            f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
            f'stroke="{stroke}" stroke-width="{width}"{extra}/>'
        )

    def hbar(self, x: float, y: float, width: float, height: float, fill: str, tip: str,
             *, rounded: bool = True) -> None:
        """Horizontal bar: square at the baseline, rounded at the data end."""
        if width <= 0:
            return
        r = min(4.0, width / 2, height / 2) if rounded else 0.0
        self.parts.append(
            f'<path d="M{x:.1f},{y:.1f} h{width - r:.1f} a{r:.1f},{r:.1f} 0 0 1 {r:.1f},{r:.1f} '
            f'v{height - 2 * r:.1f} a{r:.1f},{r:.1f} 0 0 1 {-r:.1f},{r:.1f} h{-(width - r):.1f} z" '
            f'fill="{fill}"><title>{escape(tip)}</title></path>'
        )

    def vbar(self, x: float, base: float, width: float, height: float, fill: str, tip: str) -> None:
        if height <= 0:
            return
        r = min(4.0, width / 2, height)
        self.parts.append(
            f'<path d="M{x:.1f},{base:.1f} v{-(height - r):.1f} a{r:.1f},{r:.1f} 0 0 1 {r:.1f},{-r:.1f} '
            f'h{width - 2 * r:.1f} a{r:.1f},{r:.1f} 0 0 1 {r:.1f},{r:.1f} v{height - r:.1f} z" '
            f'fill="{fill}"><title>{escape(tip)}</title></path>'
        )

    def polyline(self, points: list[tuple[float, float]], stroke: str) -> None:
        path = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        self.parts.append(
            f'<polyline points="{path}" fill="none" stroke="{stroke}" stroke-width="2" '
            f'stroke-linejoin="round" stroke-linecap="round"/>'
        )

    def dot(self, x: float, y: float, fill: str, tip: str, radius: float = 5) -> None:
        self.parts.append(
            f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{radius}" fill="{fill}" stroke="{SURFACE}" '
            f'stroke-width="2"><title>{escape(tip)}</title></circle>'
        )

    def row_label(self, left: float, y: float, value: str, *, fill: str = INK2) -> None:
        """Name of a row: to the left of the bar on the page, above it on a phone."""
        if WIDTH == NARROW:
            self.text(left, y - 6, value, fill=fill)
        else:
            self.text(left - 12, y + 15, value, anchor="end", fill=fill)

    def legend(self, x: float, y: float, items: list[tuple[str, str]]) -> None:
        start = x
        for color, label in items:
            if x > start and x + 16 + 7.0 * len(label) > WIDTH:
                x, y = start, y + 20
            self.parts.append(f'<rect x="{x:.1f}" y="{y - 9:.1f}" width="10" height="10" rx="2" fill="{color}"/>')
            self.text(x + 16, y, label, size=12.5)
            x += 16 + 7.0 * len(label) + 22

    def render(self) -> str:
        return (
            f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {self.height}" role="img" '
            f'aria-label="{escape(self.title)}" font-family="{FONT}">'
            f"<title>{escape(self.title)}</title><desc>{escape(self.description)}</desc>"
            f'<rect width="{WIDTH}" height="{self.height}" fill="{SURFACE}"/>' + "".join(self.parts) + "</svg>\n"
        )


L = {
    "ladder": {
        "title": {
            "en": "For how many of the 1,200 tuning questions the right passage was among the first eight",
            "es": "En cuántas de las 1200 preguntas de ajuste el fragmento correcto estaba entre los ocho primeros",
            "ru": "У скольких из 1\u00a0200 настроечных вопросов нужный фрагмент оказался среди первых восьми",
        },
        "target": {"en": "target 1,176, or 98%", "es": "objetivo 1176, el 98\u00a0%", "ru": "цель 1\u00a0176, это 98\u00a0%"},
        "steps": {
            "meaning_only": {"en": "Semantic search only", "es": "Solo búsqueda por significado", "ru": "Только поиск по смыслу"},
            "plus_words": {"en": "+ keyword search", "es": "+ búsqueda por palabras", "ru": "+ поиск по словам"},
            "plus_number": {"en": "+ document number", "es": "+ número de documento", "ru": "+ номер документа"},
            "plus_header": {"en": "+ header on every passage", "es": "+ cabecera en cada fragmento", "ru": "+ шапка у каждого фрагмента"},
            "voyage": {"en": "+ stronger semantic search", "es": "+ mejor búsqueda por significado", "ru": "+ поиск по смыслу сильнее"},
            "rerank_50": {"en": "+ reranker, reads the first 50", "es": "+ reranker, lee los 50 primeros", "ru": "+ реранкер, читает первые 50"},
            "no_cut": {"en": "+ reranker reads all that is found", "es": "+ reranker, lee todo lo encontrado", "ru": "+ реранкер читает всё найденное"},
            "meaning_150": {"en": "+ up to 150 passages by meaning", "es": "+ hasta 150 por significado", "ru": "+ до 150 фрагментов по смыслу"},
            "words_150": {"en": "+ up to 150 passages by words", "es": "+ hasta 150 por palabras", "ru": "+ до 150 фрагментов по словам"},
            "short_docs": {"en": "+ short documents in full", "es": "+ documentos cortos completos", "ru": "+ короткие документы целиком"},
        },
    },
    "rejected": {
        "title": {
            "en": "How many fewer of the 1,200 questions the search handles after each replacement",
            "es": "Cuántas preguntas menos, de 1200, resuelve la búsqueda tras cada cambio",
            "ru": "На сколько вопросов из 1\u00a0200 меньше находит поиск после каждой замены",
        },
        "rows": {
            "haiku_context_full": {"en": "Model-written notes instead of the header", "es": "Notas de un modelo, sin cabecera", "ru": "Пояснения модели вместо шапки"},
            "lite_full": {"en": "Lighter reranker (rerank-3-lite)", "es": "Reranker ligero (rerank-3-lite)", "ru": "Облегчённый реранкер (rerank-3-lite)"},
            "context4_full": {"en": "Embeddings that see the whole document", "es": "Embeddings que ven todo el documento", "ru": "Векторы с учётом всего документа"},
            "t800_full": {"en": "Passages of 800 tokens", "es": "Fragmentos de 800 tokens", "ru": "Фрагменты по 800 токенов"},
            "hybrid_full": {"en": "Header and notes together", "es": "Cabecera y notas juntas", "ru": "Шапка и пояснения вместе"},
            "t200_full": {"en": "Passages of 200 tokens", "es": "Fragmentos de 200 tokens", "ru": "Фрагменты по 200 токенов"},
            "translate_full": {"en": "Question translated for the search", "es": "Pregunta traducida para la búsqueda", "ru": "Перевод вопроса для поиска"},
        },
    },
    "topk": {
        "title": {
            "en": "For how many of the 1,200 questions the right passage reaches Haiku",
            "es": "En cuántas de las 1200 preguntas el fragmento correcto llega a Haiku",
            "ru": "У скольких из 1\u00a0200 вопросов нужный фрагмент доходит до Haiku",
        },
        "axis": {"en": "how many passages Haiku receives", "es": "cuántos fragmentos recibe Haiku", "ru": "сколько фрагментов получает Haiku"},
    },
    "latency": {
        "title": {
            "en": "How many seconds a complete answer took, first version, 200 questions",
            "es": "Cuántos segundos tardaba la respuesta completa, primera versión, 200 preguntas",
            "ru": "Через сколько секунд приходил готовый ответ, первая версия, 200 вопросов",
        },
        "axis": {"en": "seconds", "es": "segundos", "ru": "секунды"},
        "median": {"en": "half within", "es": "la mitad en", "ru": "половина за"},
        "p95": {"en": "95% within", "es": "el 95\u00a0% en", "ru": "95\u00a0% за"},
    },
    "cost": {
        "title": {
            "en": "What 1,000 questions cost, US dollars",
            "es": "Cuánto cuestan 1000 preguntas, en dólares",
            "ru": "Во сколько обходится 1\u00a0000 вопросов, доллары",
        },
        "rows": {
            "v1": {"en": "First version", "es": "Primera versión", "ru": "Первая версия"},
            "v2_all": {"en": "Second version", "es": "Segunda versión", "ru": "Вторая версия"},
            "v2_normal": {"en": "  normal path (74%)", "es": "  ruta normal (74\u00a0%)", "ru": "  обычный путь (74\u00a0%)"},
            "v2_direct": {"en": "  direct path (26%)", "es": "  ruta directa (26\u00a0%)", "ru": "  прямой путь (26\u00a0%)"},
        },
        "reranker": {"en": "reranker", "es": "reranker", "ru": "реранкер"},
        "answer": {"en": "Haiku", "es": "Haiku", "ru": "Haiku"},
    },
    "merge": {
        "title": {
            "en": "How many passages to leave for the reranker: the fewer, the cheaper it is, but the more questions are lost",
            "es": "Cuántos fragmentos dejar al reranker: cuantos menos, más barato sale, pero más preguntas se pierden",
            "ru": "Сколько фрагментов оставить реранкеру: чем их меньше, тем он дешевле, но тем больше вопросов теряется",
        },
        "x": {"en": "reranker cost per 1,000 questions, US dollars", "es": "coste del reranker por 1000 preguntas, en dólares", "ru": "цена реранкера на 1\u00a0000 вопросов, доллары"},
        "y": {"en": "questions lost, of 1,300 in each set", "es": "preguntas perdidas, de 1300 en cada conjunto", "ru": "потеряно вопросов из 1\u00a0300 в каждом наборе"},
        "tuning": {"en": "tuning questions", "es": "preguntas de ajuste", "ru": "настроечные вопросы"},
        "new": {"en": "new questions", "es": "preguntas nuevas", "ru": "новые вопросы"},
        "limit": {"en": "tolerance 13", "es": "tolerancia 13", "ru": "допуск 13"},
    },
    "steps": {
        "title": {
            "en": "How 2,591 correct answers out of 2,600 turned into 2,544",
            "es": "Cómo 2591 respuestas correctas de 2600 se convirtieron en 2544",
            "ru": "Как 2\u00a0591 верный ответ из 2\u00a0600 превратился в 2\u00a0544",
        },
        "rows": {
            "v1_published": {"en": "First version, first figure", "es": "Primera versión, primera cifra", "ru": "Первая версия, первая цифра"},
            "strict_definition": {"en": "Hedged answers not counted", "es": "Sin las respuestas con reservas", "ru": "Ответы с оговоркой не засчитаны"},
            "v2_same_judge": {"en": "Second version of the system", "es": "Segunda versión del sistema", "ru": "Вторая версия системы"},
            "new_judge": {"en": "Another model judges, more strictly", "es": "Evalúa otro modelo, con más rigor", "ru": "Проверяет другая модель, строже"},
            "questions_fixed": {"en": "313 questions corrected", "es": "313 preguntas corregidas", "ru": "Исправлены 313 вопросов"},
        },
        "axis": {"en": "the scale starts at 2,500", "es": "la escala empieza en 2500", "ru": "шкала начинается с 2\u00a0500"},
    },
    "kinds": {
        "title": {
            "en": "Share of answers that were not fully correct, by kind of document, per cent",
            "es": "Proporción de respuestas que no fueron del todo correctas, por tipo de documento, en porcentaje",
            "ru": "Доля ответов, которые не были полностью верными, по видам документов, проценты",
        },
        "note": {
            "en": "Kinds with fewer than 20 questions are left out",
            "es": "Se omiten los tipos con menos de 20 preguntas",
            "ru": "Виды, где меньше 20 вопросов, не показаны",
        },
    },
    "causes": {
        "title": {
            "en": "At which stage the 42 failures happened and what the employee would have received",
            "es": "En qué etapa se produjeron los 42 fallos y qué habría recibido el empleado",
            "ru": "На каком этапе случились 42 неудачи и что получил бы сотрудник",
        },
        "rows": {
            "chunking": {"en": "Document preparation", "es": "Preparación de documentos", "ru": "Подготовка документов"},
            "retrieval": {"en": "Search and reranker", "es": "Búsqueda y reranker", "ru": "Поиск и реранкер"},
            "model": {"en": "Haiku", "es": "Haiku", "ru": "Haiku"},
        },
        "false_refusal": {"en": "false refusal", "es": "negativa errónea", "ru": "ошибочный отказ"},
        "correct_with_doubt": {"en": "right value, but hedged", "es": "valor correcto, con reservas", "ru": "верное значение с оговоркой"},
        "wrong": {"en": "wrong value", "es": "valor incorrecto", "ru": "неправильное значение"},
    },
    "note": {
        "title": {
            "en": "Delivery note ALB-2021-000531. The answer to the question is the name under “Received by”",
            "es": "Albarán ALB-2021-000531. «Delivered by» significa «entregado por» y «Received by», «recibido por». La respuesta es el nombre que está bajo estas últimas palabras",
            "ru": "Накладная ALB-2021-000531. «Delivered by» значит «сдал», «Received by» — «получил». Ответ на вопрос — имя под вторыми словами",
        },
    },
    "note_cut": {
        "title": {
            "en": "Where the boundary between the passages ran on the delivery note",
            "es": "Por dónde pasó en el albarán el corte entre los fragmentos",
            "ru": "Где на накладной прошла граница фрагментов",
        },
        "one": {"en": "Passage 1", "es": "Fragmento 1", "ru": "Фрагмент 1"},
        "two": {"en": "Passage 2", "es": "Fragmento 2", "ru": "Фрагмент 2"},
        "labels_only": {"en": "the labels are here, with no names under them", "es": "están los rótulos, sin nombres debajo", "ru": "названия граф есть, имён под ними нет"},
        "names_only": {"en": "the names are here, with no labels above them", "es": "están los nombres, sin rótulos encima", "ru": "имена есть, названий граф над ними нет"},
    },
}

# The one-page delivery note that the article follows from the first chapter to the last (tax numbers and phones are left out).
NOTE_GOODS = [("Gluten-free baguette Selecta x40", "2", "cj"), ("Gluten-free baguette Premium x40", "5", "cj"),
              ("Red vermouth Hostel Pro keg 15 L", "6", "barril"), ("Brown rice Hostel Pro 1 kg", "10", "ud"),
              ("Colombian coffee beans Hostel Pro 1 kg", "6", "ud"), ("Craft beer Selecta keg 30 L", "2", "barril")]
NOTE_LABELS = ("Delivered by (driver)", "Received by (name, signature and stamp)")
NOTE_NAMES = ("Martín Marín Sanz", "Laura Peña Lozano")
NOTE_GREEN = "#1f5c46"

KINDS = {
    "email": {"en": "Emails", "es": "Correos", "ru": "Письма"},
    "delivery_note": {"en": "Delivery notes", "es": "Albaranes", "ru": "Накладные"},
    "catalog": {"en": "Catalogues", "es": "Catálogos", "ru": "Каталоги"},
    "contract": {"en": "Contracts", "es": "Contratos", "ru": "Договоры"},
    "policy": {"en": "Company policies", "es": "Normas internas", "ru": "Внутренние правила"},
    "stock": {"en": "Stock reports", "es": "Existencias", "ru": "Складские остатки"},
    "price_list": {"en": "Price lists", "es": "Tarifas", "ru": "Прайс-листы"},
    "invoice": {"en": "Invoices", "es": "Facturas", "ru": "Счета"},
    "minutes": {"en": "Meeting minutes", "es": "Actas", "ru": "Протоколы"},
    "support_ticket": {"en": "Complaints", "es": "Reclamaciones", "ru": "Жалобы"},
}


def ladder(lang: str) -> Svg:
    words = L["ladder"]
    rows = DATA["search"]["ladder"]
    total = DATA["search"]["questions"]
    left, right, top, step = (2, 330, 60, 44) if WIDTH == NARROW else (250, 660, 40, 32)
    height = top + step * len(rows) + 14
    svg = Svg(height, words["title"][lang], "; ".join(f"{r['run']}: {r['found8']}" for r in rows))
    scale = (right - left) / total
    target = 1176
    for i, row in enumerate(rows):
        y = top + i * step
        label = words["steps"][row["step"]][lang]
        svg.row_label(left, y, label)
        svg.hbar(left, y, row["found8"] * scale, 20, BLUE, f"{label}: {number(row['found8'], lang)}")
        end = left + row["found8"] * scale
        # Bars that end close to the target line put their number on its far side.
        if end > left + target * scale - 60:
            end = max(end, left + target * scale)
        svg.text(end + 8, y + 15, number(row["found8"], lang), fill=INK, weight=500)
    x = left + target * scale
    head = top - (24 if WIDTH == NARROW else 8)
    svg.line(x, head, x, height - 12, stroke=INK2, width=1.5, dash="6 4")
    if WIDTH == NARROW:  # centred on the line, the label would leave the phone picture
        svg.text(WIDTH - 2, head - 8, words["target"][lang], size=12, anchor="end")
    else:
        svg.text(x, head - 8, words["target"][lang], size=12, anchor="middle")
    if WIDTH == WIDE:
        svg.line(left, top - 8, left, height - 12, stroke=INK3)
    return svg


def rejected(lang: str) -> Svg:
    words = L["rejected"]
    alternatives = DATA["search"]["alternatives"]
    base = alternatives["header_full"]
    rows = sorted(((key, alternatives[key] - base) for key in words["rows"]), key=lambda item: item[1])
    narrow = WIDTH == NARROW
    left, right, top, step = (40, 370, 24, 44) if narrow else (330, 650, 16, 32)
    height = top + step * len(rows) + 10
    svg = Svg(height, words["title"][lang], "; ".join(f"{k}: {v:+d}" for k, v in rows))
    scale = (right - left) / 24
    svg.line(right, top - (22 if narrow else 6), right, height - 8, stroke=INK3)
    for i, (key, delta) in enumerate(rows):
        y = top + i * step
        label = words["rows"][key][lang]
        svg.text(right - 8 if narrow else left - 40, y - 6 if narrow else y + 14, label, anchor="end")
        if delta > 0:
            raise SystemExit(f"rejected: {key} gained {delta}, the chart draws losses only")
        width = abs(delta) * scale
        tip = f"{label}: {number(alternatives[key], lang)}"
        if delta:
            r = min(4.0, width / 2)
            svg.parts.append(
                f'<path d="M{right:.1f},{y:.1f} h{-(width - r):.1f} a{r:.1f},{r:.1f} 0 0 0 {-r:.1f},{r:.1f} '
                f'v{20 - 2 * r:.1f} a{r:.1f},{r:.1f} 0 0 0 {r:.1f},{r:.1f} h{width - r:.1f} z" '
                f'fill="{ORANGE}"><title>{escape(tip)}</title></path>'
            )
        svg.text(right - width - 8, y + 15, f"\u2212{abs(delta)}" if delta else "0", fill=INK, weight=500, anchor="end")
    return svg


def topk(lang: str) -> Svg:
    words = L["topk"]
    series = DATA["search"]["topk"]
    left, right, top, bottom = (44, 276, 24, 270) if WIDTH == NARROW else (60, 580, 24, 270)
    svg = Svg(320, words["title"][lang], json.dumps(series))
    low, high = 1150, 1200
    xs = [int(k) for k in series["rerank-3"]]
    x_of = lambda k: left + (k - 4) / 17 * (right - left)
    y_of = lambda v: bottom - (v - low) / (high - low) * (bottom - top)
    for tick in range(low, high + 1, 10):
        svg.line(left, y_of(tick), right, y_of(tick))
        svg.text(left - 8, y_of(tick) + 4, number(tick, lang), size=12, anchor="end", fill=INK3)
    for k in xs:
        svg.text(x_of(k), bottom + 20, str(k), size=12, anchor="middle", fill=INK3)
    svg.text((left + right) / 2, bottom + 42, words["axis"][lang], size=12.5, anchor="middle")
    for name, color in (("rerank-3", BLUE), ("rerank-3-lite", ORANGE)):
        points = [(x_of(int(k)), y_of(v)) for k, v in series[name].items()]
        svg.polyline(points, color)
        for (x, y), (k, value) in zip(points, series[name].items(), strict=True):
            svg.dot(x, y, color, f"{name}, {k}: {number(value, lang)}")
            if k in ("8", "20"):
                svg.text(x, y - 12, number(value, lang), size=12.5, fill=INK, anchor="middle", weight=500)
        svg.text(points[-1][0] + 14, points[-1][1] + 5, name, size=13)
    return svg


def latency(lang: str) -> Svg:
    words = L["latency"]
    timing = DATA["time_v1"]
    hist = {int(k): v for k, v in timing["hist_500ms"].items()}
    left, right, top, bottom = (28, 372, 46, 230) if WIDTH == NARROW else (50, 690, 46, 230)
    svg = Svg(286, words["title"][lang], json.dumps(timing["hist_500ms"]))
    first, last = 1000, 8500
    x_of = lambda ms: left + (ms - first) / (last - first) * (right - left)
    peak = 60
    y_of = lambda v: bottom - v / peak * (bottom - top)
    for tick in (0, 20, 40, 60):
        svg.line(left, y_of(tick), right, y_of(tick))
        svg.text(left - 8, y_of(tick) + 4, str(tick), size=12, anchor="end", fill=INK3)
    for start, count in hist.items():
        x = x_of(start) + 1
        width = x_of(start + 500) - x_of(start) - 2
        tip = f"{number(start / 1000, lang, 1)}–{number(start / 1000 + 0.5, lang, 1)}: {count}"
        svg.vbar(x, bottom, width, bottom - y_of(count), BLUE, tip)
    for second in range(1, 9):
        svg.text(x_of(second * 1000), bottom + 20, str(second), size=12, anchor="middle", fill=INK3)
    svg.text((left + right) / 2, bottom + 42, words["axis"][lang], size=12.5, anchor="middle")
    for key, value in (("median", timing["total_p50"]), ("p95", timing["total_p95"])):
        x = x_of(value)
        svg.line(x, top - 14, x, bottom, stroke=INK2, width=1.5, dash="6 4")
        before = WIDTH == NARROW and key == "median"
        svg.text(x - 8 if before else x + 8, top - 6, f"{words[key][lang]} {number(value / 1000, lang, 1)}", size=12.5, fill=INK,
                 anchor="end" if before else "start")
    return svg


def cost(lang: str) -> Svg:
    words = L["cost"]
    source = DATA["money"]
    rows = ["v1", "v2_all", "v2_normal", "v2_direct"]
    left, right, top, step = (2, 330, 60, 48) if WIDTH == NARROW else (220, 640, 46, 40)
    svg = Svg(top + step * len(rows) + 4, words["title"][lang],
              "; ".join(f"{r}: {source[r]['total']}" for r in rows))
    scale = (right - left) / 8
    svg.legend(left, 20, [(BLUE, words["reranker"][lang]), (ORANGE, words["answer"][lang])])
    for i, key in enumerate(rows):
        y = top + i * step
        label = words["rows"][key][lang]
        svg.row_label(left, y, label.strip(), fill=INK if not label.startswith(" ") else INK3)
        rerank, answer = source[key]["reranker"], source[key]["haiku"]
        first = rerank * scale
        if rerank:
            svg.hbar(left, y, first, 22, BLUE, f"{words['reranker'][lang]}: {money(rerank, lang)}", rounded=False)
            first += 2
        svg.hbar(left + first, y, answer * scale, 22, ORANGE, f"{words['answer'][lang]}: {money(answer, lang)}")
        svg.text(left + first + answer * scale + 8, y + 16, money(source[key]["total"], lang), fill=INK, weight=500)
    if WIDTH == WIDE:
        svg.line(left, top - 6, left, top + step * len(rows) - 10, stroke=INK3)
    return svg


def merge(lang: str) -> Svg:
    words = L["merge"]
    options = DATA["v2_options"]
    keys = [("rrf2-20", 20), ("rrf2-30", 30), ("rrf2-40", 40), ("rrf2-50", 50), ("rrf2-75", 75),
            ("rrf2-100", 100), ("rrf2-150", 150), ("rrf2-200", 200), ("rrf2-300-control", 300)]
    left, right, top, bottom = (28, 368, 64, 300) if WIDTH == NARROW else (50, 690, 64, 300)
    svg = Svg(352, words["title"][lang],
              "; ".join(f"{n}: {options[k]['usd']} / {options[k]['loss_tuning']} / {options[k]['loss_new']}" for k, n in keys))
    svg.legend(4 if WIDTH == NARROW else left, 20, [(BLUE, words["tuning"][lang]), (ORANGE, words["new"][lang])])
    svg.text(4 if WIDTH == NARROW else left - 30, 46, words["y"][lang], size=12.5)
    x_of = lambda usd: left + usd / 6.5 * (right - left)
    y_of = lambda v: bottom - v / 30 * (bottom - top)
    for tick in (0, 10, 20, 30):
        svg.line(left, y_of(tick), right, y_of(tick))
        svg.text(left - 8, y_of(tick) + 4, str(tick), size=12, anchor="end", fill=INK3)
    for tick in range(0, 7):
        svg.text(x_of(tick), bottom + 20, str(tick), size=12, anchor="middle", fill=INK3)
    svg.text((left + right) / 2, bottom + 42, words["x"][lang], size=12.5, anchor="middle")
    svg.line(left, y_of(13), right, y_of(13), stroke=INK2, width=1.5, dash="6 4")
    svg.text(right, y_of(13) - 7, words["limit"][lang], size=12.5, anchor="end")
    for field, color in (("loss_tuning", BLUE), ("loss_new", ORANGE)):
        points = [(x_of(options[k]["usd"]), y_of(options[k][field])) for k, _ in keys]
        svg.polyline(points, color)
        for (x, y), (key, kept) in zip(points, keys, strict=True):
            svg.dot(x, y, color, f"{kept}: {money(options[key]['usd'], lang)}, {options[key][field]}")
    for key, kept in keys:
        if kept in (20, 50, 75, 150, 300):
            highest = max(options[key]["loss_tuning"], options[key]["loss_new"])
            svg.text(x_of(options[key]["usd"]) + (8 if kept < 75 else 0), y_of(highest) - 12, str(kept),
                     size=12.5, fill=INK, weight=600 if kept == 75 else 400,
                     anchor="start" if kept < 75 else "middle")
    return svg


def steps(lang: str) -> Svg:
    words = L["steps"]
    rows = DATA["history"]["steps"]
    left, right, top, step = (8, 320, 22, 48) if WIDTH == NARROW else (300, 650, 16, 38)
    svg = Svg(top + step * len(rows) + 22, words["title"][lang], "; ".join(f"{k}: {v}" for k, v in rows))
    low, high = 2500, 2600
    scale = (right - left) / (high - low)
    for i, (key, value) in enumerate(rows):
        y = top + i * step
        x = left + (value - low) * scale
        svg.line(left, y + 11, right, y + 11)
        svg.row_label(left, y + (4 if WIDTH == NARROW else 0), words["rows"][key][lang])
        if i:
            previous = left + (rows[i - 1][1] - low) * scale
            svg.line(previous, y + 11, x, y + 11, stroke=MUTED, width=4)
        svg.dot(x, y + 11, BLUE, f"{words['rows'][key][lang]}: {number(value, lang)}", 6)
        svg.text(right + 12, y + 15, number(value, lang), fill=INK, weight=500)
    svg.text(left, top + step * len(rows) + 10, words["axis"][lang], size=12, fill=INK3)
    return svg


def kinds(lang: str) -> Svg:
    words = L["kinds"]
    source = DATA["baseline"]["by_kind"]
    rows = sorted(((k, 100 - 100 * source[k]["full"] / source[k]["n"]) for k in KINDS), key=lambda r: -r[1])
    left, right, top, step = (2, 330, 22, 42) if WIDTH == NARROW else (190, 640, 12, 30)
    svg = Svg(top + step * len(rows) + 24, words["title"][lang], "; ".join(f"{k}: {v:.1f}" for k, v in rows))
    scale = (right - left) / 7.5
    for i, (key, share) in enumerate(rows):
        y = top + i * step
        missed = source[key]["n"] - source[key]["full"]
        svg.row_label(left, y, KINDS[key][lang])
        svg.hbar(left, y, share * scale, 19, BLUE, f"{KINDS[key][lang]}: {missed} / {source[key]['n']}")
        svg.text(left + share * scale + 8, y + 14, number(share, lang, 1), fill=INK, weight=500)
    if WIDTH == WIDE:
        svg.line(left, top - 4, left, top + step * len(rows) - 6, stroke=INK3)
    svg.text(left, top + step * len(rows) + 14, words["note"][lang], size=12, fill=INK3)
    return svg


def causes(lang: str) -> Svg:
    words = L["causes"]
    source = DATA["baseline"]["causes"]
    left, right, top, step = (2, 340, 80, 48) if WIDTH == NARROW else (200, 640, 46, 40)
    svg = Svg(top + step * 3 + 2, words["title"][lang], json.dumps(source))
    parts = (("false_refusal", BLUE), ("correct_with_doubt", ORANGE), ("wrong", VIOLET))
    svg.legend(2 if WIDTH == NARROW else 20, 20, [(color, words[key][lang]) for key, color in parts])
    scale = (right - left) / 30
    for i, cause in enumerate(("chunking", "retrieval", "model")):
        y = top + i * step
        svg.row_label(left, y, words["rows"][cause][lang])
        x = left
        present = [(key, color) for key, color in parts if source[cause][key]]
        for key, color in present:
            width = source[cause][key] * scale
            svg.hbar(x, y, width - 2, 22, color, f"{words[key][lang]}: {source[cause][key]}",
                     rounded=key == present[-1][0])
            x += width
        svg.text(x + 6, y + 16, str(source[cause]["n"]), fill=INK, weight=500)
    if WIDTH == WIDE:
        svg.line(left, top - 6, left, top + step * 3 - 10, stroke=INK3)
    return svg


def sheet(svg: Svg, x: float, y: float, width: float, height: float) -> None:
    """A piece of paper."""
    svg.parts.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{width:.1f}" height="{height:.1f}" rx="3" fill="#fdfcfa" stroke="{MUTED}"/>')


def note_top(svg: Svg, x: float, y: float, width: float) -> float:
    """The delivery note down to the last line of goods; returns where it ends."""
    size = 11.5 if WIDTH == NARROW else 13
    svg.text(x, y, "Mesa Viva Distribución S.L.", size=size + 2, fill=NOTE_GREEN, weight=600)
    svg.line(x, y + 9, x + width, y + 9, stroke=NOTE_GREEN, width=1.5)
    svg.text(x, y + 33, "DELIVERY NOTE", size=size + 3, fill=INK, weight=600)
    y += 56
    for i, (label, value) in enumerate((("Delivery note no.", "ALB-2021-000531"), ("Consignee", "Cervejaria Atlântico Lisboa Lda"))):
        svg.text(x + i * width * 0.42, y, label, size=size - 1.5, fill=INK3)
        svg.text(x + i * width * 0.42, y + 17, value, size=size, fill=INK, weight=500)
    svg.text(x, y + 40, "Delivery date: 26/05/2021", size=size)
    y += 64
    columns = (x, x + width * 0.74, x + width * 0.88)
    for row, bold in ((("Description", "Quantity" if WIDTH == WIDE else "Qty", "Unit"), 600), *((goods, 400) for goods in NOTE_GOODS)):
        for column, value in zip(columns, row, strict=True):
            svg.text(column, y, value, size=size - 0.5, fill=INK if bold == 600 else INK2, weight=bold)
        svg.line(x, y + 7, x + width, y + 7)
        y += 22
    return y


def note_pair(svg: Svg, x: float, y: float, width: float, pair: tuple[str, str], weight: int) -> None:
    size = 10.5 if WIDTH == NARROW else 13
    svg.text(x, y, pair[0], size=size, fill=INK, weight=weight)
    svg.text(x + width * 0.4, y, pair[1], size=size, fill=INK, weight=weight)


def note(lang: str) -> Svg:
    left, width = (16, 348) if WIDTH == NARROW else (100, 520)
    svg = Svg(396, L["note"]["title"][lang], f"{NOTE_LABELS[0]}: {NOTE_NAMES[0]}; {NOTE_LABELS[1]}: {NOTE_NAMES[1]}")
    sheet(svg, left - 14, 4, width + 28, 388)
    y = note_top(svg, left, 34, width) + 16
    svg.parts.append(f'<rect x="{left + width * 0.4 - 8:.1f}" y="{y - 17:.1f}" width="{width * 0.6 + 10:.1f}" height="58" rx="4" '
                     f'fill="#eef3f9" stroke="{BLUE}"/>')
    note_pair(svg, left, y, width, NOTE_LABELS, 600)
    note_pair(svg, left, y + 30, width, NOTE_NAMES, 400)
    svg.text(left + width, y + 58, "Customer copy", size=11, anchor="end", fill=INK3)
    return svg


def note_cut(lang: str) -> Svg:
    words = L["note_cut"]
    left, width = (16, 348) if WIDTH == NARROW else (100, 520)
    svg = Svg(478, words["title"][lang], f"{words['one'][lang]}: … {' | '.join(NOTE_LABELS)}. {words['two'][lang]}: {' | '.join(NOTE_NAMES)}")
    svg.text(left - 14, 14, words["one"][lang], size=13, fill=INK, weight=600)
    svg.text(left + width + 14, 14, words["labels_only"][lang], size=12, fill=ORANGE, anchor="end")
    sheet(svg, left - 14, 24, width + 28, 336)
    y = note_top(svg, left, 54, width) + 16
    note_pair(svg, left, y, width, NOTE_LABELS, 600)
    svg.line(2, 378, WIDTH - 2, 378, stroke=ORANGE, width=2, dash="7 5")
    svg.text(left - 14, 402, words["two"][lang], size=13, fill=INK, weight=600)
    svg.text(left + width + 14, 402, words["names_only"][lang], size=12, fill=ORANGE, anchor="end")
    sheet(svg, left - 14, 412, width + 28, 60)
    note_pair(svg, left, 437, width, NOTE_NAMES, 400)
    svg.text(left + width, 460, "Customer copy", size=11, anchor="end", fill=INK3)
    return svg


CHARTS = {f.__name__: f for f in (ladder, rejected, topk, latency, cost, merge, steps, kinds, causes, note, note_cut)}


def main() -> None:
    global WIDTH
    OUT.mkdir(parents=True, exist_ok=True)
    titles: dict[str, dict[str, str]] = {}
    for name, build in CHARTS.items():
        for lang in LANGS:
            svg = build(lang)
            (OUT / f"{name}-{lang}.svg").write_text(svg.render(), encoding="utf-8", newline="\n")
            titles.setdefault(name, {})[lang] = svg.title
            WIDTH = NARROW
            (OUT / f"{name}-{lang}-narrow.svg").write_text(build(lang).render(), encoding="utf-8", newline="\n")
            WIDTH = WIDE
    (OUT / "titles.json").write_text(json.dumps(titles, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{len(CHARTS)} charts x {len(LANGS)} languages x 2 widths")


if __name__ == "__main__":
    main()
