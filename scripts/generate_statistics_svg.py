"""Generate all dashboard assets with python -m scripts.generate_statistics_svg."""
from pathlib import Path
from tempfile import TemporaryDirectory
from time import perf_counter
from xml.etree import ElementTree as ET

from scripts.calculate_statistics import metrics
from scripts.generate_activity_charts import overview, month_chart, recent_chart, languages, consistency

OUTPUT = Path(__file__).resolve().parents[1] / "assets" / "statistics"


def images(snapshot):
    m = metrics(snapshot.days, snapshot.incomplete)
    for theme in ("dark", "light", "mobile-dark", "mobile-light"):
        dark, mobile = theme.endswith("dark"), theme.startswith("mobile")
        for name, image in (
            ("statistics", overview(snapshot, m, dark, mobile)),
            ("monthly-activity", month_chart(snapshot.days, dark, mobile)),
            ("recent-activity", recent_chart(snapshot.days, dark, mobile)),
            ("languages", languages(snapshot.portfolio, dark, mobile)),
            ("consistency", consistency(snapshot.days, m, dark, mobile)),
        ):
            ET.fromstring(image)
            yield f"{name}-{theme}.svg", image.encode("utf-8")


def generate(snapshot, output=OUTPUT):
    print(snapshot.retrieved.isoformat(), snapshot.days[0][0], snapshot.days[-1][0])
    print(metrics(snapshot.days, snapshot.incomplete), snapshot.portfolio)
    if snapshot.differences:
        print("Daily differences on", ", ".join(str(row[0]) for row in snapshot.differences),
              "— public counts used throughout")
    started = perf_counter()
    with TemporaryDirectory(dir=output) as temp:
        for name, data in images(snapshot):
            print(name, len(data))
            (Path(temp)/name).write_bytes(data)
        for path in Path(temp).glob("*.svg"):
            path.replace(output/path.name)
    print(f"Rendered, checked and wrote files in {perf_counter()-started:.4f}s")


if __name__ == "__main__":
    from scripts.update_profile import main
    main()
