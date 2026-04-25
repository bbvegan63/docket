import io

from PIL import Image, ImageDraw, ImageFont

from src.processor import DocumentResult

WIDTH = 640
SIDE = 14
HEADER_H = 40
ROW_H = 34
TITLE_H = 48
FONT_SIZE = 14
TITLE_SIZE = 15

DATE_W = 90
AMOUNT_W = 128
FOREIGN_W = 118

BG = (255, 255, 255)
TITLE_BG = (44, 62, 80)
HEADER_BG = (58, 80, 100)
ROW_ODD = (245, 248, 251)
ROW_EVEN = (255, 255, 255)
TOTAL_BG = (235, 239, 242)
FG = (30, 30, 30)
HEADER_FG = (255, 255, 255)
BORDER = (210, 218, 226)
ACCENT = (41, 128, 185)

# Summary layout
SMRY_TYPE_NAME_W = 100
SMRY_TYPE_COUNT_W = 44
SMRY_TYPE_AMOUNT_W = 130
SMRY_TYPE_BAR_W = WIDTH - SIDE * 2 - SMRY_TYPE_NAME_W - SMRY_TYPE_COUNT_W - SMRY_TYPE_AMOUNT_W
SMRY_TYPE_ROW_H = 36
SMRY_TYPE_BAR_T = 10

SMRY_MERCH_NAME_W = 200
SMRY_MERCH_AMOUNT_W = 130
SMRY_MERCH_BAR_W = WIDTH - SIDE * 2 - SMRY_MERCH_NAME_W - SMRY_MERCH_AMOUNT_W
SMRY_MERCH_ROW_H = 40
SMRY_MERCH_BAR_T = 14
SMRY_MERCH_MAX = 8

SMRY_SECTION_H = 26
SMRY_SECTION_BG = (245, 247, 250)
SMRY_SECTION_FG = (120, 134, 150)
SMRY_BAR_TRACK = (220, 230, 240)
SMRY_MERCH_BAR_COLOR = (41, 128, 185)

TYPE_COLORS: dict[str, tuple[int, int, int]] = {
    "statement": (52, 152, 219),
    "receipt":   (46, 204, 113),
    "invoice":   (243, 156, 18),
    "tax":       (231, 76, 60),
    "bank":      (155, 89, 182),
    "unknown":   (149, 165, 166),
}


def _load_font(size: int) -> ImageFont.ImageFont:
    try:
        return ImageFont.load_default(size=size)
    except TypeError:
        return ImageFont.load_default()


def _fit(draw: ImageDraw.ImageDraw, text: str, font, max_px: int) -> str:
    if draw.textlength(text, font=font) <= max_px:
        return text
    avg = max(1.0, draw.textlength("n", font=font))
    chars = int(max_px / avg)
    while chars > 0 and draw.textlength(text[:chars] + "…", font=font) > max_px:
        chars -= 1
    return (text[:chars] + "…") if chars < len(text) else text


def render_transactions(result: DocumentResult) -> bytes:
    txns = result.transactions
    has_foreign = any(t.foreign_amount for t in txns)

    merchant_w = WIDTH - SIDE * 2 - DATE_W - AMOUNT_W - (FOREIGN_W if has_foreign else 0)
    height = TITLE_H + HEADER_H + ROW_H * max(len(txns), 1) + ROW_H

    img = Image.new("RGB", (WIDTH, height), BG)
    draw = ImageDraw.Draw(img)
    font = _load_font(FONT_SIZE)
    title_font = _load_font(TITLE_SIZE)

    def ty(row_top: int, row_height: int) -> int:
        return row_top + (row_height - FONT_SIZE) // 2

    # Title bar
    draw.rectangle([0, 0, WIDTH, TITLE_H], fill=TITLE_BG)
    draw.text((SIDE, ty(0, TITLE_H)), f"{result.issuer}  ·  {result.date}",
              fill=HEADER_FG, font=title_font)
    total_label = f"{result.currency} {result.total:,.2f}"
    tw = draw.textlength(total_label, font=title_font)
    draw.text((WIDTH - SIDE - tw, ty(0, TITLE_H)), total_label,
              fill=(189, 215, 238), font=title_font)

    # Column header
    y = TITLE_H
    draw.rectangle([0, y, WIDTH, y + HEADER_H], fill=HEADER_BG)
    x = SIDE
    cols = [("Date", DATE_W), ("Merchant", merchant_w), ("Amount", AMOUNT_W)]
    if has_foreign:
        cols.append(("Foreign", FOREIGN_W))
    for label, w in cols:
        draw.text((x, ty(y, HEADER_H)), label, fill=HEADER_FG, font=font)
        x += w

    # Data rows
    y = TITLE_H + HEADER_H
    for i, txn in enumerate(txns):
        draw.rectangle([0, y, WIDTH, y + ROW_H], fill=ROW_ODD if i % 2 else ROW_EVEN)
        draw.line([0, y, WIDTH, y], fill=BORDER)

        row_ty = ty(y, ROW_H)
        x = SIDE
        draw.text((x, row_ty), txn.date, fill=FG, font=font)
        x += DATE_W
        draw.text((x, row_ty), _fit(draw, txn.merchant, font, merchant_w - 8), fill=FG, font=font)
        x += merchant_w
        amt = f"{txn.currency} {txn.amount:,.2f}"
        aw = draw.textlength(amt, font=font)
        draw.text((x + AMOUNT_W - aw - 8, row_ty), amt, fill=FG, font=font)
        x += AMOUNT_W
        if has_foreign and txn.foreign_amount:
            fs = f"{txn.foreign_currency} {txn.foreign_amount:,.2f}"
            fw = draw.textlength(fs, font=font)
            draw.text((x + FOREIGN_W - fw - 8, row_ty), fs, fill=FG, font=font)

        y += ROW_H

    # Total row
    draw.rectangle([0, y, WIDTH, y + ROW_H], fill=TOTAL_BG)
    draw.line([0, y, WIDTH, y], fill=BORDER)
    row_ty = ty(y, ROW_H)
    draw.text((SIDE, row_ty), f"{len(txns)} transaction{'s' if len(txns) != 1 else ''}",
              fill=FG, font=font)
    total_label = f"{result.currency} {result.total:,.2f}"
    tw = draw.textlength(total_label, font=font)
    x = SIDE + DATE_W + merchant_w
    draw.text((x + AMOUNT_W - tw - 8, row_ty), total_label, fill=ACCENT, font=font)

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def _bar(
    draw: ImageDraw.ImageDraw,
    x: int, y_top: int, y_bot: int,
    total_w: int, fill_w: int,
    track: tuple, color: tuple,
) -> None:
    r = (y_bot - y_top) // 2
    draw.rounded_rectangle([x, y_top, x + total_w, y_bot], radius=r, fill=track)
    if fill_w > 0:
        if fill_w >= r * 2:
            draw.rounded_rectangle([x, y_top, x + fill_w, y_bot], radius=r, fill=color)
        else:
            draw.rectangle([x, y_top, x + fill_w, y_bot], fill=color)


def _section(draw: ImageDraw.ImageDraw, y: int, label: str, font) -> None:
    draw.rectangle([0, y, WIDTH, y + SMRY_SECTION_H], fill=SMRY_SECTION_BG)
    draw.line([0, y, WIDTH, y], fill=BORDER)
    draw.text((SIDE, y + (SMRY_SECTION_H - FONT_SIZE) // 2),
              label.upper(), fill=SMRY_SECTION_FG, font=font)


def render_summary(
    prefix: str,
    currency: str,
    by_type: dict[str, tuple[int, float]],
    merchants: list[tuple[str, float]],
    grand_count: int,
    grand_total: float,
) -> bytes:
    n_merch = min(len(merchants), SMRY_MERCH_MAX)
    height = (TITLE_H
              + SMRY_SECTION_H + len(by_type) * SMRY_TYPE_ROW_H
              + SMRY_SECTION_H + n_merch * SMRY_MERCH_ROW_H + 8)

    img = Image.new("RGB", (WIDTH, height), BG)
    draw = ImageDraw.Draw(img)
    font = _load_font(FONT_SIZE)
    title_font = _load_font(TITLE_SIZE)
    label_font = _load_font(11)

    def mid(row_top: int, row_h: int) -> int:
        return row_top + (row_h - FONT_SIZE) // 2

    # Title bar
    draw.rectangle([0, 0, WIDTH, TITLE_H], fill=TITLE_BG)
    draw.text((SIDE, mid(0, TITLE_H)),
              f"📊 {prefix}  ·  {grand_count} document{'s' if grand_count != 1 else ''}",
              fill=HEADER_FG, font=title_font)
    total_label = f"{currency} {grand_total:,.2f}"
    tw = draw.textlength(total_label, font=title_font)
    draw.text((WIDTH - SIDE - tw, mid(0, TITLE_H)),
              total_label, fill=(189, 215, 238), font=title_font)

    # By-type section
    y = TITLE_H
    _section(draw, y, "By category", label_font)
    y += SMRY_SECTION_H

    for i, (doc_type, (count, total)) in enumerate(
        sorted(by_type.items(), key=lambda kv: -kv[1][1])
    ):
        bg = ROW_ODD if i % 2 else ROW_EVEN
        draw.rectangle([0, y, WIDTH, y + SMRY_TYPE_ROW_H], fill=bg)
        draw.line([0, y, WIDTH, y], fill=BORDER)

        row_mid = mid(y, SMRY_TYPE_ROW_H)
        x = SIDE
        draw.text((x, row_mid),
                  _fit(draw, doc_type.capitalize(), font, SMRY_TYPE_NAME_W - 4),
                  fill=FG, font=font)
        x += SMRY_TYPE_NAME_W
        draw.text((x, row_mid), f"×{count}", fill=SMRY_SECTION_FG, font=font)
        x += SMRY_TYPE_COUNT_W

        bar_y_top = y + (SMRY_TYPE_ROW_H - SMRY_TYPE_BAR_T) // 2
        bar_y_bot = bar_y_top + SMRY_TYPE_BAR_T
        fill_px = int(SMRY_TYPE_BAR_W * total / grand_total) if grand_total > 0 else 0
        color = TYPE_COLORS.get(doc_type, (127, 140, 141))
        _bar(draw, x, bar_y_top, bar_y_bot, SMRY_TYPE_BAR_W, fill_px, SMRY_BAR_TRACK, color)
        x += SMRY_TYPE_BAR_W

        amt = f"{currency} {total:,.2f}"
        aw = draw.textlength(amt, font=font)
        draw.text((x + SMRY_TYPE_AMOUNT_W - aw, row_mid), amt, fill=FG, font=font)
        y += SMRY_TYPE_ROW_H

    # Top-merchants section
    _section(draw, y, "Top merchants", label_font)
    y += SMRY_SECTION_H

    max_merch = merchants[0][1] if merchants else 1.0
    for i, (merchant, amount) in enumerate(merchants[:SMRY_MERCH_MAX]):
        bg = ROW_ODD if i % 2 else ROW_EVEN
        draw.rectangle([0, y, WIDTH, y + SMRY_MERCH_ROW_H], fill=bg)
        draw.line([0, y, WIDTH, y], fill=BORDER)

        row_mid = mid(y, SMRY_MERCH_ROW_H)
        x = SIDE
        draw.text((x, row_mid),
                  _fit(draw, merchant, font, SMRY_MERCH_NAME_W - 8),
                  fill=FG, font=font)
        x += SMRY_MERCH_NAME_W

        bar_y_top = y + (SMRY_MERCH_ROW_H - SMRY_MERCH_BAR_T) // 2
        bar_y_bot = bar_y_top + SMRY_MERCH_BAR_T
        fill_px = int(SMRY_MERCH_BAR_W * amount / max_merch) if max_merch > 0 else 0
        _bar(draw, x, bar_y_top, bar_y_bot,
             SMRY_MERCH_BAR_W, fill_px, SMRY_BAR_TRACK, SMRY_MERCH_BAR_COLOR)
        x += SMRY_MERCH_BAR_W

        amt = f"{currency} {amount:,.2f}"
        aw = draw.textlength(amt, font=font)
        draw.text((x + SMRY_MERCH_AMOUNT_W - aw, row_mid), amt, fill=FG, font=font)
        y += SMRY_MERCH_ROW_H

    buf = io.BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()
