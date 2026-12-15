"""Put numbers and letters on the screenshots of QGIS, and save them as the figures of the chapters.

  python figures/annotate.py ch01

The screenshots are in figures/raw/, made by `python qgis/shoot.py ch01`. Next to a picture whose parts get a mark
is a .json file that says where those parts are, so a number sits on its part even when a later QGIS version moves
it. The marks are numbers and letters only, without words, so the same figure serves the English and the
Indonesian chapter; the words are in the list under the figure.
"""
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "figures" / "raw"
OUT = [ROOT / "en" / "images", ROOT / "id" / "images"]
MARK, INK, EDGE = "#b3261e", "#ffffff", "#8a8a8a"          # mark fill, mark text, picture border
FONT = "C:/Windows/Fonts/segoeuib.ttf"


def mark(draw, x, y, text, r=15):
    draw.ellipse([x - r, y - r, x + r, y + r], fill=MARK, outline=INK, width=2)
    draw.text((x, y - 1), text, fill=INK, font=ImageFont.truetype(FONT, int(r * 1.25)), anchor="mm")


def save(image, name):
    image = image.convert("RGB")
    ImageDraw.Draw(image).rectangle([0, 0, image.width - 1, image.height - 1], outline=EDGE)
    for folder in OUT:
        folder.mkdir(parents=True, exist_ok=True)
        image.save(folder / name, optimize=True)
    print(f"{name}: {image.width} x {image.height}")


def ch01():
    """Marks on the field calculator only; the other pictures go in as they are."""
    for name in ("01-delimited", "01-map", "01-table", "01-values", "01-null-preview", "01-coalesce", "01-no-depth"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")

    image = Image.open(RAW / "01-calculator.png").convert("RGB")
    parts = json.loads((RAW / "01-calculator.json").read_text(encoding="utf-8"))
    draw = ImageDraw.Draw(image)

    def right_end(key, dx=-20, fy=0.5):
        x, y, w, h = parts[key][:4]
        return x + w + dx, y + h * fy

    editor = parts["editor"]
    places = {
        "1": right_end("widget:mNewFieldGroupBox", fy=0.15),
        "2": right_end("editor", fy=0.5),
        "3": (editor[0] + editor[2] - 22, editor[1] + editor[3] + 18),           # after the last operator button
        "4": (parts["label:mPreviewLabel"][0] + 90, parts["label:mPreviewLabel"][1] + 8),
        "5": right_end("widget:txtSearchEdit", dx=-24),
        "6": right_end("help_browser", dx=-36, fy=0.12),
    }
    for text, (x, y) in places.items():
        mark(draw, x, y, text)
    save(image, "01-calculator.png")


def ch02():
    """A mark on the lone earthquake of the whole-layer view and on the message of the status bar."""
    for name in ("02-select-dialog", "02-case", "02-depth-classes"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")

    # The lone point: the canvas showed 127.4 W to 149.6 E and 80.7 S to 103.3 N (figures/raw/ch02-checks.txt);
    # the earthquake is at 120.84 W, 35.54 N.
    image = Image.open(RAW / "02-whole-layer.png").convert("RGB")
    x, y, w, h = json.loads((RAW / "02-whole-layer.json").read_text(encoding="utf-8"))["canvas"]
    px = x + (-120.84 - -127.4) / (149.6 - -127.4) * w
    py = y + (103.3 - 35.54) / (103.3 - -80.7) * h
    draw = ImageDraw.Draw(image)
    draw.ellipse([px - 14, py - 14, px + 14, py + 14], outline=MARK, width=3)
    mark(draw, px + 34, py - 26, "1")
    save(image, "02-whole-layer.png")

    image = Image.open(RAW / "02-status-count.png").convert("RGB")
    parts = json.loads((RAW / "02-status-count.json").read_text(encoding="utf-8"))
    locator = parts["status:LocatorWidget"]
    draw = ImageDraw.Draw(image)
    mark(draw, locator[0] + locator[2] + 265, locator[1] - 14, "1")      # just above the end of the message
    save(image, "02-status-count.png")


def ch03():
    """No marks: the pictures go in as they are."""
    for name in ("03-format", "03-regexp", "03-country-values", "03-table"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch04():
    """No marks: the pictures go in as they are."""
    for name in ("04-convert", "04-table-after"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch05():
    """The Layers panel cut out of the window; marks on the button that saves a user expression and on the saved one."""
    for name in ("05-filter", "05-store"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    x, y, w, h = json.loads((RAW / "05-decades.json").read_text(encoding="utf-8"))["panel:Layers"]
    save(Image.open(RAW / "05-decades.png").crop((x, y, x + w, y + h)), "05-decades.png")

    image = Image.open(RAW / "05-user-expression.png").convert("RGB")
    parts = json.loads((RAW / "05-user-expression.json").read_text(encoding="utf-8"))
    draw = ImageDraw.Draw(image)
    bx, by, bw, bh = parts["save"]
    draw.line([bx + bw // 2, by + bh // 2, 222, by + bh // 2], fill=MARK, width=3)   # from the button to the mark
    draw.ellipse([bx - 1, by - 1, bx + bw, by + bh], outline=MARK, width=2)
    mark(draw, 236, by + bh // 2, "1")                            # right of the toolbar
    tx, ty, tw, th = parts["tree"]
    mark(draw, tx + 150, ty + th - 12, "2")                       # after the saved expression, last row of the tree
    save(image, "05-user-expression.png")


def ch06():
    """Marks on the Symbol button and Advanced of the Symbology page, and on the Size button of the symbol settings."""
    for name in ("06-size-mag", "06-assistant", "06-size-legend", "06-order-dialog", "06-final", "06-colour-override"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")

    image = Image.open(RAW / "06-symbology.png").convert("RGB")
    parts = json.loads((RAW / "06-symbology.json").read_text(encoding="utf-8"))
    draw = ImageDraw.Draw(image)
    x, y, w, h = parts["symbol"]
    mark(draw, x + w + 40, y + h // 2, "1")                       # right of the Symbol button
    x, y, w, h = parts["advanced"]
    mark(draw, x - 18, y + h // 2, "2")                           # left of Advanced
    save(image, "06-symbology.png")

    image = Image.open(RAW / "06-selector.png").convert("RGB")
    x, y, w, h = json.loads((RAW / "06-selector.json").read_text(encoding="utf-8"))["size"]
    draw = ImageDraw.Draw(image)
    draw.ellipse([x - 3, y - 3, x + w + 2, y + h + 2], outline=MARK, width=2)
    mark(draw, x - 20, y + h // 2 - 16, "1")                      # up and left of the Size button
    save(image, "06-selector.png")


def ch07():
    """The Labels page with marks on the expression button and Allow HTML formatting; the Sumatra views cut to the
    same corner (Aceh to Nias) and set side by side or one above the other, each with its number."""
    for name in ("07-strong", "07-final"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")

    image = Image.open(RAW / "07-labels-page.png").convert("RGB")
    x, y, w, h = json.loads((RAW / "07-labels-page.json").read_text(encoding="utf-8"))["value"]
    draw = ImageDraw.Draw(image)
    mark(draw, x + w - 12, y + h + 22, "1")                       # under the expression button at the end of Value
    mark(draw, 440, 471, "2")                                      # right of Allow HTML formatting (Text tab)
    save(image, "07-labels-page.png")

    corner = (150, 150, 750, 450)                                  # Aceh to Nias in the 1100 x 731 canvas pictures

    def panels(names, name, across):
        parts = [Image.open(RAW / f"{n}.png").convert("RGB").crop(corner) for n in names]
        w, h = parts[0].size
        out = Image.new("RGB", (w * len(parts) + 10 * (len(parts) - 1), h) if across else (w, h * len(parts) + 10 * (len(parts) - 1)), "white")
        draw = ImageDraw.Draw(out)
        for i, part in enumerate(parts):
            at = (i * (w + 10), 0) if across else (0, i * (h + 10))
            out.paste(part, at)
            mark(draw, at[0] + 22, at[1] + 22, str(i + 1))
        save(out, name)

    panels(["07-sumatra-long", "07-sumatra-wrapped"], "07-wrap.png", True)
    panels(["07-sumatra-html-newline", "07-sumatra-html-bold", "07-sumatra-html"], "07-html.png", False)
    panels(["07-sumatra-html", "07-sumatra-final"], "07-priority.png", True)


def ch08():
    """The generator settings and maps as taken; the measurement cut to the ring of 2004, with marks on the two
    clicks; the Measure dialog cut to its total."""
    for name in ("08-generator", "08-rings", "08-sticks"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    clicks = json.loads((RAW / "08-measure.json").read_text(encoding="utf-8"))
    (ax, ay), (bx, by) = clicks["a"], clicks["b"]
    image = Image.open(RAW / "08-measure.png").convert("RGB")
    draw = ImageDraw.Draw(image)
    draw.line([ax, ay, bx, by], fill=MARK, width=3)                # the measured line, drawn over the faint one
    mark(draw, ax - 24, ay - 24, "1")                              # up and left of the centre
    mark(draw, bx + 24, by - 24, "2")                              # up and right of the point on the ring
    box = (int(ax - 200), int(ay - 180), int(bx + 120), int(ay + 180))
    save(image.crop(box), "08-measure.png")
    save(Image.open(RAW / "08-measure-dialog.png").crop((0, 150, 450, 215)), "08-measure-total.png")


def ch09():
    """Dialogs as taken; the frames of 19 August cut to north Lombok, with marks on the two M6.9 shocks: 1 on the
    5 August shock, 2 on the 19 August shock (only 2 in the frame where earthquakes are instants)."""
    for name in ("09-temporal-field", "09-temporal-expressions", "09-controller", "09-title-dialog"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    shocks = json.loads((RAW / "09-thirty-shocks.json").read_text(encoding="utf-8"))
    (ax, ay), (bx, by) = shocks["5 August"], shocks["19 August"]
    box = (int(ax - 330), int(ay - 190), int(bx + 330), int(by + 160))
    for name, marks in (("09-instant", "2"), ("09-thirty", "12"), ("09-fade", "12")):
        image = Image.open(RAW / f"{name}.png").convert("RGB")
        draw = ImageDraw.Draw(image)
        if "1" in marks:
            mark(draw, ax - 26, ay - 26, "1")                      # up and left of the 5 August shock
        if "2" in marks:
            mark(draw, bx + 26, by + 26, "2")                      # down and right of the 19 August shock
        save(image.crop(box), f"{name}.png")
    image = Image.open(RAW / "09-title.png").convert("RGB")
    canvas_top = 216                                               # the title bar sits at the top of the canvas
    save(image.crop((box[0], canvas_top - 5, box[2], box[3])), "09-title.png")


def ch10():
    """The field calculator cut to the expression and its preview; the maps and the table as taken."""
    for name in ("10-within", "10-first"):
        save(Image.open(RAW / f"{name}.png").crop((0, 180, 385, 528)), f"{name}.png")
    for name in ("10-selected", "10-provinces-table", "10-slab"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch11():
    """The field calculator cut to the expression and its preview; the maps, the dialogs and the table as taken."""
    for name in ("11-types", "11-main-array"):
        save(Image.open(RAW / f"{name}.png").crop((0, 180, 385, 548)), f"{name}.png")
    for name in ("11-sequence", "11-relations", "11-form", "11-main-table", "11-slabs"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch12():
    """The field calculator cut to the expression and its preview; the dialogs and the maps as taken."""
    save(Image.open(RAW / "12-local.png").crop((0, 180, 385, 548)), "12-local.png")
    for name in ("12-project-variables", "12-layer-variables", "12-whole-8", "12-lombok", "12-zones"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch13():
    """The dialogs, the form, the table and the map as taken."""
    for name in ("13-new-layer", "13-form-page", "13-new-report", "13-display-page", "13-maptip", "13-add-action", "13-action"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


def ch14():
    """The two algorithm dialogs, the lines on the canvas, the layout, the Atlas panel and one exported page."""
    for name in ("14-fieldcalc", "14-geometry", "14-lines", "14-layout", "14-atlas-dock"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")
    save(Image.open(RAW / "14-main_shock_4.png").convert("RGB"), "14-page-4.png")


def ch15():
    """The Function Editor, the help of the new function, and the lines to the towns."""
    for name in ("15-function-editor", "15-function-help", "15-towns"):
        save(Image.open(RAW / f"{name}.png"), f"{name}.png")


if __name__ == "__main__":
    {"ch01": ch01, "ch02": ch02, "ch03": ch03, "ch04": ch04, "ch05": ch05, "ch06": ch06, "ch07": ch07, "ch08": ch08,
     "ch09": ch09, "ch10": ch10, "ch11": ch11, "ch12": ch12, "ch13": ch13, "ch14": ch14, "ch15": ch15}[sys.argv[1]]()
