# scripts/utils.py
import re
import datetime

YEN_RE = re.compile(r"¥\s*([\d,]+)")
MODEL_RE = re.compile(r"([A-Z0-9\-+./]{1,}\s*\d*/[A-Z0-9\-+.]+|[-A-Z0-9+*/.]+)")

def today_iso():
    return datetime.date.today().isoformat()


def to_int_price(text: str) -> int:
    cleaned = (
        text.replace("　", " ")
            .replace("\xa0", " ")
            .replace("\u3000", " ")
            .replace(",", "")
            .strip()
    )

    # パターン1: ¥または￥のあとに数字（例: ¥50）
    m = re.search(r"[¥￥]\s*([0-9]+)", cleaned)
    if m:
        val = int(m.group(1))
        return val

    # パターン2: テキストの最後に数字だけ（¥がない可能性）
    parts = cleaned.split()
    if parts and parts[-1].isdigit():
        val = int(parts[-1])
        return val

    return 0
def guess_card_id(model_text: str, pack: str) -> str:
    import re

    text = model_text.strip().upper()
    pack = (pack or "").strip().lower()

    m = re.match(r"(\d{1,4})\s*/\s*([\w\-\+]+)", text)
    if not m:
        return ""

    number = m.group(1)
    suffix = m.group(2).lower()

    # --- プロモ判定 ---
    if pack == "その他" and re.search(r"(sm|sv|xy|bw|l|m)[\-/]p", suffix):
        prefix = re.split(r"[\-/]", suffix)[0]
        card_id = f"{prefix}-p-{number}"
        return card_id

    if pack and pack != "その他":
        card_id = f"{pack}-{number}-{suffix}"
        return card_id

    card_id = f"other-{number}-{suffix}"
    return card_id

