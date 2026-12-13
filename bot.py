import io
import os
import re
import json
import asyncio
import discord
from discord import app_commands

# Đọc cấu hình từ file .env (cần python-dotenv) hoặc biến môi trường của hệ thống.
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass


def require(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise SystemExit(f"Thiếu biến môi trường {name}. Hãy thêm nó vào file .env (chạy trên máy) hoặc tab Variables (chạy trên Railway).")
    return value


def require_id(name: str) -> int:
    value = require(name).strip()
    if not value.isdigit():
        raise SystemExit(
            f"{name} phải là một dãy SỐ (ID Discord), hiện đang là: {value!r}.\n"
            "Bật Developer Mode trong Discord, chuột phải vào category/kênh, chọn 'Sao chép ID'."
        )
    return int(value)


TOKEN = require("TOKEN")
GUILD_ID = int(os.getenv("GUILD_ID") or 1503922700408586240)
STAFF_ROLE_ID = int(os.getenv("STAFF_ROLE_ID") or 1565924629321621547)
BANNER_URL = os.getenv("BANNER_URL")  # (tuỳ chọn) link ảnh banner cho panel

GUILD = discord.Object(id=GUILD_ID)
PRICE_EMOJI = "<a:emoji_95:1581307522688483550>"
# Mặc định lưu prices.json và state.json ngay trong thư mục dự án (có thể đổi bằng biến PRICES_FILE)
PRICES_FILE = os.getenv("PRICES_FILE") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "prices.json")
STATE_FILE = os.path.join(os.path.dirname(PRICES_FILE), "state.json")

# ====================== THƯƠNG HIỆU ======================
BRAND = "BirthdayTime.gg"
COLOR_BRAND = 0x7C5CFF
COLOR_OK = 0x2ECC71
COLOR_WARN = 0xF1C40F
COLOR_DANGER = 0xED4245
COLOR_PRICE = 0xF1C40F

F_CUSTOMER = "<:member:1547566263381794846> Khách"
F_PRICE = "<a:coin:1548707654459727964> Giá"
F_STATUS = " Trạng thái"
F_SERVICE = "<a:click:1571456863336276010> Dịch vụ"
F_ACCOUNT = " Tài khoản"
F_PASSWORD = " Mật khẩu"
F_NOTE = " Ghi chú (Yêu cầu thêm cho shop)"

CATEGORY_EMOJI = {
    "Raid": "<a:lightning:1548700219443646656>", "Sword & Gun": "<a:crab:1548515170203209728>", "Mele": "<a:rooster:1548514657889820762>", "Race": "<a:deer:1548514158994259978>",
    "Cày Beli & Fragment": "<a:coin:1548707654459727964>", "Cày Level & Quest Sea1": "<a:amor:1571401480722845848>",
    "Cày Mastery": "<a:click:1571456863336276010>", "Sea Event": "<a:pirate:1553606595299119165>", "Item": "<a:liemmlem:1547243663078195210>",
}


def make_embed(title=None, desc=None, color=COLOR_BRAND, guild=None, footer=None, stamp=True):
    e = discord.Embed(title=title, description=desc, color=color)
    e.set_footer(text=footer or BRAND, icon_url=guild.icon.url if guild and guild.icon else None)
    if stamp:
        e.timestamp = discord.utils.utcnow()
    return e


def notice(text, kind="info", guild=None, title=None):
    color, icon = {
        "ok": (COLOR_OK, "<a:verify:1548178353859596320>"), "error": (COLOR_DANGER, "❌"),
        "warn": (COLOR_WARN, "<a:failed:1548973085741547580>"), "info": (COLOR_BRAND, "ℹ️"),
    }[kind]
    return make_embed(title=title or f"{icon} {BRAND}", desc=text, color=color, guild=guild, stamp=False)


# ====================== BẢNG GIÁ MẶC ĐỊNH ======================
def _g(name, items):
    return {"name": name, "items": [{"label": l, "price": p} for l, p in items]}


DEFAULT_PRICES = [
    {"title": "Raid", "groups": [_g(None, [
        ("Full Dought", "35k"), ("Full Phoenix", "45k"), ("Full Rumble", "40k"),
        ("Full Shadow", "35k"), ("Full Gravity (V2)", "35k"), ("Full Eagle (V2)", "20k"),
        ("Full Pain", "55k"), ("Full Control", "55k"),
    ])]},
    {"title": "Sword & Gun", "groups": [_g(None, [
        ("Yama", "20k"), ("Tushita", "20k"), ("CDK", "40k"), ("Spike Trident", "10k"),
