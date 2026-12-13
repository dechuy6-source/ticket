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
TICKET_CATEGORY_ID = 1555942008671969280  # Category chứa các kênh ticket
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
        ("Lưỡi hái bóng tối", "20k"), ("Fox Lamp", "20k"), ("Shark Anchor", "30k"),
        ("Soul Guitar", "25k"), ("Dragon Storm", "25k"), ("Dragon Hearts", "25k"),
        ("Saishi", "10k"), ("Shizu", "10k"), ("Oroshi", "10k"), ("Triple Katana", "30k"),
    ])]},
    {"title": "Mele", "groups": [_g(None, [
        ("Super Human", "20k"), ("Electric Claw", "10k"), ("Dark Step", "10k"),
        ("Shark Karate (V2)", "10k"), ("Shark Karate (V3)", "30k"),
        ("Dragon Talon (V2)", "10k"), ("Dragon Talon (V3)", "30k"),
        ("God Human", "30k"), ("Sanguine Art", "30k"), ("Combat (V2)", "45k"),
    ])]},
    {"title": "Race", "groups": [
        _g(None, [
            ("Human (V1,V2,V3)", "10k"), ("Mink (V1,V2,V3)", "10k"), ("Shark (V1,V2,V3)", "10k"),
            ("Sky (V1,V2,V3)", "30k"), ("Ghoul (V1,V2,V3)", "30k"),
            ("Cyborg (V1,V2,V3)", "30k"), ("Draco (V1,V2,V3)", "30k"),
        ]),
        _g("Race v4", [
            ("V3-V4 Full Gear Human", "40k"), ("V3-V4 Full Gear Mink", "40k"),
            ("V3-V4 Full Gear Shark", "40k"), ("V3-V4 Full Gear Sky", "40k"),
            ("V3-V4 Full Gear Ghoul", "40k"), ("V3-V4 Full Gear Cyborg", "40k"),
            ("V3-V4 Full Gear Draco", "80k"),
        ]),
    ]},
    {"title": "Cày Beli & Fragment", "groups": [
        _g("Beli", [("5M", "10k"), ("50M", "50k"), ("100M", "100k")]),
        _g("Fragment", [("1.000", "1k"), ("50.000", "45k"), ("100.000", "90k")]),
    ]},
    {"title": "Cày Level & Quest Sea1", "groups": [
        _g("Level", [("1 - 700", "30k"), ("700 - 1500", "40k"), ("1500 - 2800", "50k"), ("100 level", "5k")]),
        _g("Quest Sea 1", [("10/40", "10k"), ("20/40", "20k"), ("30/40", "30k"), ("40/40", "40k")]),
    ]},
    {"title": "Cày Mastery", "groups": [_g(None, [
        ("1 - 300 Vũ Khí", "10k"), ("1 - 600 Vũ Khí", "20k"),
        ("1 - 300 Trái", "15k"), ("1 - 600 Trái", "40k"),
    ])]},
    {"title": "Sea Event", "groups": [_g(None, [
        ("Leviathan Tiki", "40k"), ("Leviathan Hydra", "40k"), ("Đền Cáo Full", "50k"),
    ])]},
    {"title": "Item", "groups": [_g(None, [
        ("Nguyên Thạch Bóng Tối", "5k"), ("Full Đai Dojo", "40k"),
        ("Mảnh Gương", "20k"), ("Gạt Cần", "20k"),
    ])]},
]

FOOTER_NOTE = "NẾU MUỐN CÀY CÁI KHÁC GHI RÕ\nTRONG TICKET NẾU ĐC ADMIN SẼ NHẬN."


def _load_json(path, default):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return default


def _save_json(path, data):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


PRICES = _load_json(PRICES_FILE, json.loads(json.dumps(DEFAULT_PRICES)))


def save_prices():
    _save_json(PRICES_FILE, PRICES)


_counter_lock = asyncio.Lock()


async def next_ticket_number() -> int:
    async with _counter_lock:
        state = _load_json(STATE_FILE, {"ticket": 0})
        state["ticket"] += 1
        _save_json(STATE_FILE, state)
        return state["ticket"]


def flat_items(cat):
    """[(tên nhóm con hoặc None, item)] của 1 nhóm dịch vụ."""
    return [(g["name"], it) for g in cat["groups"] for it in g["items"]]


def full_label(group, item):
    return f"{group} • {item['label']}" if group else item["label"]


def price_embeds(guild=None):
    embeds = []
    for i, c in enumerate(PRICES):
        lines = []
        if i == 0:
            lines.append("# Cày thuê Blox fruit")
        lines.append(f"# {c['title']}")
        for g in c["groups"]:
            if g["name"]:
                lines.append(f"• {g['name']}")
            for it in g["items"]:
                lines.append(f"{PRICE_EMOJI} {it['label']}: {it['price']}")
        last = i == len(PRICES) - 1
        if last:
            lines.append(f"\n**{FOOTER_NOTE}**")
        e = discord.Embed(description="\n".join(lines), color=COLOR_PRICE)
        if last:
            e.set_footer(text=f"{BRAND} • Bảng giá", icon_url=guild.icon.url if guild and guild.icon else None)
            e.timestamp = discord.utils.utcnow()
        embeds.append(e)
    return embeds


# ====================== TIỆN ÍCH ======================
def is_staff(member: discord.Member) -> bool:
    # Quyền staff chung: role staff hoặc quyền quản trị viên.
    return (
        any(r.id == STAFF_ROLE_ID for r in member.roles)
        or member.guild_permissions.administrator
    )


def can_edit_price(member: discord.Member) -> bool:
    # Riêng sửa giá: bắt buộc phải có đúng STAFF_ROLE_ID, admin không được bỏ qua.
    return any(role.id == STAFF_ROLE_ID for role in member.roles)


def owner_id_of(channel: discord.TextChannel):
    if channel.topic and channel.topic.startswith("ticket:"):
        return int(channel.topic.split(":")[1])
    return None


def get_field(embed: discord.Embed, name: str):
    for f in embed.fields:
        if f.name == name:
            return f.value
    return None


def set_field(embed: discord.Embed, name: str, value: str):
    for i, f in enumerate(embed.fields):
        if f.name == name:
            embed.set_field_at(i, name=name, value=value, inline=f.inline)
            return


# ====================== CHỌN DỊCH VỤ (dùng cho Đăng ký & Sửa giá) ======================
def step_embed(mode, step, text, guild):
    title = " Đăng ký dịch vụ" if mode == "register" else " Sửa giá dịch vụ"
    total = 3 if mode == "register" else 3
    return make_embed(f"{title} • Bước {step}/{total}", text, COLOR_BRAND, guild, stamp=False)


class CategorySelect(discord.ui.Select):
    def __init__(self, mode: str):
        super().__init__(
            placeholder="Chọn nhóm dịch vụ...",
            options=[
                discord.SelectOption(
                    label=c["title"], value=str(i),
                    emoji=CATEGORY_EMOJI.get(c["title"], "<a:shopping:1553606684037881866>"),
                    description=f"{len(flat_items(c))} dịch vụ",
                )
                for i, c in enumerate(PRICES)
            ],
        )
        self.mode = mode

    async def callback(self, interaction: discord.Interaction):
        ci = int(self.values[0])
        view = discord.ui.View(timeout=300)
        view.add_item(ItemSelect(self.mode, ci))
        cat = PRICES[ci]
        text = f"Nhóm: **{CATEGORY_EMOJI.get(cat['title'], '<a:shopping:1553606684037881866>')} {cat['title']}**\nHãy chọn dịch vụ cụ thể ở menu bên dưới."
        await interaction.response.edit_message(embed=step_embed(self.mode, 2, text, interaction.guild), view=view)


class ItemSelect(discord.ui.Select):
    def __init__(self, mode: str, ci: int):
        self.mode, self.ci = mode, ci
        options = [
            discord.SelectOption(
                label=full_label(g, it)[:100], value=str(n), description=f"Giá: {it['price']}"[:100]
            )
            for n, (g, it) in enumerate(flat_items(PRICES[ci]))
        ]
        super().__init__(placeholder="Chọn dịch vụ...", options=options[:25])

    async def callback(self, interaction: discord.Interaction):
        group, item = flat_items(PRICES[self.ci])[int(self.values[0])]
        name = f"{PRICES[self.ci]['title']} • {full_label(group, item)}"
        if self.mode == "edit":
            if not can_edit_price(interaction.user):
                return await interaction.response.send_message(
                    embed=notice("Chỉ staff mới sửa được giá.", "error", interaction.guild), ephemeral=True
                )
            return await interaction.response.send_modal(EditPriceModal(item, name))
        await interaction.response.send_modal(TicketModal(name, item["price"]))


def select_view(mode: str) -> discord.ui.View:
    view = discord.ui.View(timeout=300)
    view.add_item(CategorySelect(mode))
    return view


# ====================== MODAL ĐĂNG KÝ ======================
class TicketModal(discord.ui.Modal, title=BRAND):
    def __init__(self, service_name: str, price: str):
        super().__init__()
        self.service_name, self.price = service_name, price
        self.add_item(discord.ui.TextDisplay(f"**Chọn dịch vụ:** {service_name}\n**Giá:** {price}"))
        self.account = discord.ui.TextInput(placeholder="Tên đăng nhập Roblox", max_length=100)
        self.password = discord.ui.TextInput(placeholder="Mật khẩu tài khoản", max_length=100)
        self.note = discord.ui.TextInput(
            style=discord.TextStyle.paragraph,
            required=False,
            placeholder="VD: Cày xong báo mình, không đổi vũ khí...",
            max_length=500,
        )
        self.add_item(discord.ui.Label(text="Tài khoản", component=self.account))
        self.add_item(discord.ui.Label(text="Mật khẩu", component=self.password))
        self.add_item(discord.ui.Label(text="Ghi chú (Yêu cầu thêm cho shop)", component=self.note))

    async def on_submit(self, interaction: discord.Interaction):
        await interaction.response.defer(ephemeral=True)
        guild, user = interaction.guild, interaction.user
        # Tạo ticket trực tiếp trong category có ID được cấu hình.
        category = guild.get_channel(TICKET_CATEGORY_ID)
        if category is None:
            try:
                category = await guild.fetch_channel(TICKET_CATEGORY_ID)
            except discord.NotFound:
                raise RuntimeError(
                    f"Không tìm thấy category ID {TICKET_CATEGORY_ID}. "
                    "Hãy kiểm tra ID và đảm bảo category thuộc server này."
                )
        if not isinstance(category, discord.CategoryChannel):
            raise RuntimeError(
                f"ID {TICKET_CATEGORY_ID} không phải là category Discord."
            )

        # Mỗi người chỉ 1 ticket
        for ch in category.text_channels:
            if ch.topic == f"ticket:{user.id}":
                return await interaction.followup.send(
                    embed=notice(f"Bạn đã có một ticket đang mở: {ch.mention}\nVui lòng đóng ticket cũ trước khi tạo mới.", "warn", guild),
                    ephemeral=True,
                )

        staff_role = guild.get_role(STAFF_ROLE_ID)
        overwrites = {
            guild.default_role: discord.PermissionOverwrite(view_channel=False),
            guild.me: discord.PermissionOverwrite(
                view_channel=True, send_messages=True, embed_links=True,
                attach_files=True, read_message_history=True, manage_channels=True,
            ),
            user: discord.PermissionOverwrite(
                view_channel=True, send_messages=True,
                read_message_history=True, attach_files=True,
            ),
            staff_role: discord.PermissionOverwrite(
                view_channel=True, send_messages=True,
                read_message_history=True, manage_messages=True,
            ),
        }
        num = await next_ticket_number()
        channel = await guild.create_text_channel(
            name=f"ticket-{num:04d}-{user.name}"[:90],
            category=category,
            topic=f"ticket:{user.id}",
            overwrites=overwrites,
        )

        embed = make_embed(
            f"🎫 Ticket #{num:04d}",
            "Cảm ơn bạn đã đăng ký dịch vụ!\nNhân viên sẽ phản hồi bạn ngay tại kênh này.",
            COLOR_OK, guild, footer=f"{BRAND} • Ticket #{num:04d}",
        )
        embed.set_author(name=user.display_name, icon_url=user.display_avatar.url)
        embed.set_thumbnail(url=user.display_avatar.url)
        embed.add_field(name=F_CUSTOMER, value=user.mention)
        embed.add_field(name=F_PRICE, value=self.price)
        embed.add_field(name=F_STATUS, value="🟢 Đang chờ nhân viên")
        embed.add_field(name=F_SERVICE, value=self.service_name, inline=False)
        embed.add_field(name=F_ACCOUNT, value=f"`{self.account.value}`")
        # Mật khẩu dạng spoiler: staff bấm vào mới thấy
        embed.add_field(name=F_PASSWORD, value=f"||{self.password.value}||")
        embed.add_field(name=F_NOTE, value=self.note.value or "Không có", inline=False)

        await channel.send(
            content=f"{user.mention} {staff_role.mention}", embed=embed, view=TicketView()
        )
        await interaction.followup.send(
            embed=notice(f"Ticket của bạn đã được tạo: {channel.mention}\nVui lòng chờ nhân viên phản hồi.", "ok", guild,
                         title="<a:verify:1548178353859596320> Tạo ticket thành công"),
            ephemeral=True,
        )

    async def on_error(self, interaction: discord.Interaction, error: Exception):
        print("TicketModal lỗi:", repr(error))
        embed = notice("Không tạo được ticket. Hãy báo admin kiểm tra quyền tạo category/kênh và quyền của bot.", "error", interaction.guild)
        if interaction.response.is_done():
            await interaction.followup.send(embed=embed, ephemeral=True)
        else:
            await interaction.response.send_message(embed=embed, ephemeral=True)


# ====================== SỬA GIÁ ======================
class EditPriceModal(discord.ui.Modal, title="Sửa giá"):
    def __init__(self, item: dict, name: str):
        super().__init__()
        self.item, self.name = item, name
        self.add_item(discord.ui.TextDisplay(f"**Dịch vụ:** {name}"))
        self.new_price = discord.ui.TextInput(default=item["price"], placeholder="VD: 35k", max_length=30)
        self.add_item(discord.ui.Label(text="Giá mới", component=self.new_price))

    async def on_submit(self, interaction: discord.Interaction):
        if not can_edit_price(interaction.user):
            return await interaction.response.send_message(
                embed=notice("Chỉ staff mới sửa được giá.", "error", interaction.guild), ephemeral=True
            )
        old = self.item["price"]
        self.item["price"] = self.new_price.value.strip()
        save_prices()
        await interaction.response.send_message(
            embed=notice(f"**{self.name}**\n`{old}` → `{self.item['price']}`", "ok", interaction.guild,
                         title="<a:verify:1548178353859596320> Đã cập nhật giá"),
            ephemeral=True,
        )


class PriceView(discord.ui.View):
    def __init__(self, staff: bool):
        super().__init__(timeout=600)
        if not staff:
            self.remove_item(self.edit)  # chỉ staff mới thấy nút Sửa giá

    @discord.ui.button(label="Sửa giá", emoji="<a:amor:1571401480722845848>", style=discord.ButtonStyle.primary)
    async def edit(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not can_edit_price(interaction.user):
            return await interaction.response.send_message(
                embed=notice("Chỉ staff mới sửa được giá.", "error", interaction.guild), ephemeral=True
            )
        await interaction.response.send_message(
            embed=step_embed("edit", 1, "Chọn nhóm dịch vụ cần sửa giá.", interaction.guild),
            view=select_view("edit"), ephemeral=True,
        )

    @discord.ui.button(label="Thoát", emoji="<a:failed:1548973085741547580>", style=discord.ButtonStyle.danger)
    async def exit(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.defer()
        await interaction.delete_original_response()


# ====================== PANEL ======================
class PanelView(discord.ui.View):
    def __init__(self):
        super().__init__(timeout=None)

    @discord.ui.button(
        label="Đăng ký dịch vụ",
        emoji=discord.PartialEmoji.from_str("<a:click:1571456863336276010>"),
        style=discord.ButtonStyle.success,
        custom_id="panel:register",
    )
    async def register(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            embed=step_embed("register", 1, "Chọn **nhóm dịch vụ** bạn muốn đăng ký ở menu bên dưới.", interaction.guild),
            view=select_view("register"), ephemeral=True,
        )

    @discord.ui.button(
        label="Bảng giá",
        emoji=discord.PartialEmoji.from_str("<a:coin:1548707654459727964>"),
        style=discord.ButtonStyle.primary,
        custom_id="panel:prices",
    )
    async def prices(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            embeds=price_embeds(interaction.guild), view=PriceView(can_edit_price(interaction.user)), ephemeral=True
        )


# ====================== TRONG TICKET ======================
class ConfirmClose(discord.ui.View):
    def __init__(self, channel: discord.TextChannel):
        super().__init__(timeout=60)
        self.channel = channel

    @discord.ui.button(label="Xác nhận đóng", emoji="<a:failed:1548973085741547580>", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            embed=notice("Đang lưu transcript và đóng ticket...", "info", interaction.guild), view=None
        )
        await close_ticket(interaction, self.channel)

    @discord.ui.button(label="Huỷ", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: discord.Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=notice("Đã huỷ, ticket vẫn được giữ nguyên.", "ok", interaction.guild), view=None)


class TicketView(discord.ui.View):
    def __init__(self, claimed: bool = False):
        super().__init__(timeout=None)
        if claimed:
            self.claim.disabled = True
            self.claim.label = "Đã nhận"

    @discord.ui.button(label="Nhận ticket", emoji="<:emoji_33:1521139800902471782>", style=discord.ButtonStyle.success, custom_id="ticket:claim")
    async def claim(self, interaction: discord.Interaction, button: discord.ui.Button):
        if not is_staff(interaction.user):
            return await interaction.response.send_message(
                embed=notice("Chỉ staff mới nhận được ticket.", "error", interaction.guild), ephemeral=True
            )
        embed = interaction.message.embeds[0]
        status = get_field(embed, F_STATUS) or ""
        if "<@" in status:
            return await interaction.response.send_message(
                embed=notice(f"Ticket này đã được nhận: {status}", "warn", interaction.guild), ephemeral=True
            )
        set_field(embed, F_STATUS, f"🟡 Đang xử lý bởi {interaction.user.mention}")
        embed.color = COLOR_WARN
        await interaction.response.edit_message(embed=embed, view=TicketView(claimed=True))
        await interaction.channel.send(
            embed=make_embed(None, f"<:emoji_33:1521139800902471782> {interaction.user.mention} đã tiếp nhận ticket này và sẽ hỗ trợ bạn.",
                             COLOR_WARN, interaction.guild, stamp=False)
        )

    @discord.ui.button(label="Đóng ticket", emoji="<a:failed:1548973085741547580>", style=discord.ButtonStyle.danger, custom_id="ticket:close")
    async def close(self, interaction: discord.Interaction, button: discord.ui.Button):
        channel = interaction.channel
        if not is_staff(interaction.user) and interaction.user.id != owner_id_of(channel):
            return await interaction.response.send_message(
                embed=notice("Bạn không có quyền đóng ticket này.", "error", interaction.guild), ephemeral=True
            )
        await interaction.response.send_message(
            embed=notice("Bạn có chắc muốn đóng ticket này?\nToàn bộ nội dung sẽ được lưu lại và kênh sẽ bị xoá.", "warn",
                         interaction.guild, title="<a:verify:1548178353859596320> Xác nhận đóng ticket"),
            view=ConfirmClose(channel), ephemeral=True,
        )


async def close_ticket(interaction: discord.Interaction, channel: discord.TextChannel):
    guild, closer = interaction.guild, interaction.user
    owner_id = owner_id_of(channel)
    messages = [m async for m in channel.history(limit=1000, oldest_first=True)]

    # Lấy thông tin ticket từ embed đầu tiên của bot
    service = price = status = number = "—"
    for m in messages:
        if m.author.id == bot.user.id and m.embeds and get_field(m.embeds[0], F_STATUS):
            e = m.embeds[0]
            service = get_field(e, F_SERVICE) or "—"
            price = get_field(e, F_PRICE) or "—"
            status = get_field(e, F_STATUS) or "—"
            if e.footer and e.footer.text:
                found = re.search(r"#\d+", e.footer.text)
                number = found.group(0) if found else "—"
            break
    staff_match = re.search(r"<@!?(\d+)>", status)
    handler = f"<@{staff_match.group(1)}>" if staff_match else "Chưa có"

    now = discord.utils.utcnow()
    header = [
        f"=== TRANSCRIPT • {BRAND} • Ticket {number} ===",
        f"Dịch vụ : {service}",
        f"Giá     : {price}",
        f"Mở lúc  : {channel.created_at:%Y-%m-%d %H:%M:%S} UTC",
        f"Đóng lúc: {now:%Y-%m-%d %H:%M:%S} UTC",
        f"Đóng bởi: {closer} ({closer.id})",
        "=" * 50,
    ]
    body = []
    for m in messages:
        extra = " [embed]" if m.embeds else ""
        files = "".join(f" [file: {a.url}]" for a in m.attachments)
        body.append(f"[{m.created_at:%Y-%m-%d %H:%M:%S}] {m.author}: {m.content}{extra}{files}")
    data = io.BytesIO("\n".join(header + body).encode("utf-8"))

    # Không gửi transcript sang kênh log; không cần LOG_CHANNEL_ID.
    log_ch = None
    if log_ch:
        log = make_embed(f"📁 Ticket {number} đã đóng", color=COLOR_DANGER, guild=guild)
        log.add_field(name="Khách", value=f"<@{owner_id}>")
        log.add_field(name="Nhân viên phụ trách", value=handler)
        log.add_field(name="Đóng bởi", value=closer.mention)
        log.add_field(name="Dịch vụ", value=service, inline=False)
        log.add_field(name="Giá", value=price)
        log.add_field(name="Mở lúc", value=discord.utils.format_dt(channel.created_at, "f"))
        log.add_field(name="Số tin nhắn", value=str(len(messages)))
        await log_ch.send(embed=log, file=discord.File(data, filename=f"transcript-{number.strip('#')}.txt"))

    # Báo cho khách (nếu khách mở DM)
    owner = guild.get_member(owner_id) if owner_id else None
    if owner:
        dm = make_embed(" Ticket của bạn đã được đóng",
                        f"Ticket **{number}** • {service}\nCảm ơn bạn đã sử dụng dịch vụ của **{BRAND}**! 💜",
                        COLOR_BRAND, guild)
        try:
            await owner.send(embed=dm)
        except discord.HTTPException:
            pass

    await channel.send(embed=make_embed(" Ticket đã đóng", f"Ticket được đóng bởi {closer.mention}.\nKênh sẽ bị xoá sau **5 giây**.",
                                        COLOR_DANGER, guild))
    await asyncio.sleep(5)
    await channel.delete()


# ====================== BOT ======================
class Bot(discord.Client):
    def __init__(self):
        super().__init__(intents=discord.Intents.default())
        self.tree = app_commands.CommandTree(self)

    async def setup_hook(self):
        # Đăng ký view để nút vẫn hoạt động sau khi restart bot
        self.add_view(PanelView())
        self.add_view(TicketView())
        await self.tree.sync(guild=GUILD)

    async def on_ready(self):
        print(f"Bot online: {self.user}")
        await self.change_presence(activity=discord.Activity(type=discord.ActivityType.watching, name=f"{BRAND} • Tickets"))
        # Chỉ dùng được trên server cho phép: rời mọi server khác
        for g in self.guilds:
            if g.id != GUILD_ID:
                print(f"Rời server không được phép: {g.name} ({g.id})")
                await g.leave()

    async def on_guild_join(self, guild: discord.Guild):
        if guild.id != GUILD_ID:
            print(f"Bị thêm vào server không được phép, tự rời: {guild.name} ({guild.id})")
            await guild.leave()


bot = Bot()


@bot.tree.error
async def on_app_command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
    print("Lỗi lệnh:", repr(error))
    embed = notice("Đã có lỗi xảy ra, vui lòng thử lại sau.", "error", interaction.guild)
    if interaction.response.is_done():
        await interaction.followup.send(embed=embed, ephemeral=True)
    else:
        await interaction.response.send_message(embed=embed, ephemeral=True)


@bot.tree.command(name="setup-ticket", description="Gửi bảng mở ticket dịch vụ cày thuê", guild=GUILD)
@app_commands.default_permissions(administrator=True)
async def setup_ticket(interaction: discord.Interaction):
    desc = (
        "Hãy bấm nút `Đăng ký dịch vụ` để chọn dịch vụ cày thuê\n"
        "Giá các dịch vụ ở nút `Bảng giá` hãy bấm vào để xem\n\n"
        "<a:thongbao:1548169803540201582> **Lưu ý:** Tài khoản của bạn phải có xác minh 2 bước để tránh bị mất tài khoản\n"
        "<a:liemmlem:1547243663078195210> Những ai boost server sẽ được giảm giá 10% cho các dịch vụ trên 100k"
    )
    embed = make_embed(BRAND, desc, COLOR_BRAND, interaction.guild, footer=f"{BRAND} • Bấm nút bên dưới để bắt đầu")
    if interaction.guild.icon:
        embed.set_thumbnail(url=interaction.guild.icon.url)
    if BANNER_URL:
        embed.set_image(url=BANNER_URL)
    await interaction.channel.send(embed=embed, view=PanelView())
    await interaction.response.send_message(embed=notice("Đã gửi panel!", "ok", interaction.guild), ephemeral=True)


if __name__ == "__main__":
    bot.run(TOKEN)