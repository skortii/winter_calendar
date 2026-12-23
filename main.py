import asyncio
import base64
import calendar
import json
import os
import random
from datetime import datetime

import flet as ft

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")
CAN_PRICE = 150


def load_data():
    """Load calendar records; old integer-based records remain supported."""
    if not os.path.exists(DATA_FILE):
        return {}
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def save_data(data):
    """Write atomically so a restart or interrupted write is less likely to corrupt data."""
    temp_file = DATA_FILE + ".tmp"
    with open(temp_file, "w", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False)
    os.replace(temp_file, DATA_FILE)


def get_record_kind(value):
    """Return (kind, count). Legacy integers mean sober/alcohol as before."""
    if isinstance(value, dict):
        if value.get("type") == "nonalcoholic":
            try:
                return "nonalcoholic", max(1, int(value.get("count", 1)))
            except (TypeError, ValueError):
                return "nonalcoholic", 1
        return "unknown", 0
    if isinstance(value, int):
        return ("sober", 0) if value == 0 else ("alcohol", max(0, value))
    return "unknown", 0


def main(page: ft.Page):
    page.title = "Зимний календарь"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    page.spacing = 0

    records = load_data()
    now = datetime.now()
    current_year = now.year
    current_month = now.month
    selected_date = None

    months_ru = [
        "", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь",
        "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"
    ]

    total_sober_text = ft.Text(
        size=36, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800
    )
    total_nonalc_text = ft.Text(
        size=13, weight=ft.FontWeight.W_600, color=ft.Colors.AMBER_900
    )
    month_stats_sober = ft.Text(
        size=13, weight=ft.FontWeight.W_600, color=ft.Colors.GREEN_900
    )
    month_stats_cans = ft.Text(
        size=13, weight=ft.FontWeight.W_600, color=ft.Colors.DEEP_ORANGE_800
    )
    month_stats_nonalc = ft.Text(
        size=13, weight=ft.FontWeight.W_600, color=ft.Colors.AMBER_900
    )
    month_spent_formula = ft.Text(size=12, weight=ft.FontWeight.W_600)
    month_spent_status = ft.Text(size=13, weight=ft.FontWeight.BOLD)
    month_label = ft.Text(
        size=19, weight=ft.FontWeight.W_700, color=ft.Colors.BLUE_GREY_900
    )
    calendar_grid = ft.Column(spacing=7, horizontal_alignment=ft.CrossAxisAlignment.CENTER)

    alcohol_custom_input = ft.TextField(
        label="Другое число банок",
        keyboard_type=ft.KeyboardType.NUMBER,
        width=190,
        height=48,
        text_size=14,
        border_radius=12,
    )
    nonalc_custom_input = ft.TextField(
        label="Другое число банок",
        keyboard_type=ft.KeyboardType.NUMBER,
        width=190,
        height=48,
        text_size=14,
        border_radius=12,
    )

    def set_day_value(kind, count=0):
        if not selected_date:
            return
        if kind == "clear":
            records.pop(selected_date, None)
        elif kind == "sober":
            records[selected_date] = 0
        elif kind == "alcohol":
            records[selected_date] = int(count)
        elif kind == "nonalcoholic":
            # New record format; existing integer records are not rewritten.
            records[selected_date] = {"type": "nonalcoholic", "count": int(count)}
        save_data(records)
        dialog.open = False
        update_ui()

    def save_custom_alcohol(e):
        value = (alcohol_custom_input.value or "").strip()
        if value.isdigit() and int(value) > 0:
            set_day_value("alcohol", int(value))
            alcohol_custom_input.value = ""

    def save_custom_nonalc(e):
        value = (nonalc_custom_input.value or "").strip()
        if value.isdigit() and int(value) > 0:
            set_day_value("nonalcoholic", int(value))
            nonalc_custom_input.value = ""

    def choice_button(label, callback, color, width=62, icon=None):
        return ft.Button(
            label,
            on_click=callback,
            width=width,
            height=46,
            bgcolor=color,
            color=ft.Colors.WHITE,
            icon=icon,
        )

    dialog = ft.AlertDialog(
        modal=True,
        title=ft.Text("Отметить день", weight=ft.FontWeight.BOLD),
        content=ft.Column(
            [
                ft.Text("Как прошёл день?", size=14, weight=ft.FontWeight.W_600),
                ft.Button(
                    "Без алкоголя",
                    icon=ft.Icons.CHECK_CIRCLE,
                    bgcolor=ft.Colors.GREEN_600,
                    color=ft.Colors.WHITE,
                    height=48,
                    expand=True,
                    on_click=lambda e: set_day_value("sober"),
                ),
                ft.Divider(height=8),
                ft.Text("Алкогольные банки", size=13, color=ft.Colors.DEEP_ORANGE_800,
                        weight=ft.FontWeight.W_600),
                ft.Row(
                    [
                        choice_button(str(n), lambda e, count=n: set_day_value("alcohol", count),
                                      ft.Colors.DEEP_ORANGE_500)
                        for n in range(1, 5)
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=7,
                ),
                ft.Row(
                    [
                        alcohol_custom_input,
                        ft.IconButton(
                            ft.Icons.CHECK_CIRCLE,
                            icon_color=ft.Colors.DEEP_ORANGE_700,
                            tooltip="Сохранить количество",
                            on_click=save_custom_alcohol,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=4,
                ),
                ft.Divider(height=8),
                ft.Text("Безалкогольное пиво", size=13, color=ft.Colors.AMBER_900,
                        weight=ft.FontWeight.W_600),
                ft.Row(
                    [
                        choice_button(str(n), lambda e, count=n: set_day_value("nonalcoholic", count),
                                      ft.Colors.AMBER_700)
                        for n in range(1, 5)
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=7,
                ),
                ft.Row(
                    [
                        nonalc_custom_input,
                        ft.IconButton(
                            ft.Icons.CHECK_CIRCLE,
                            icon_color=ft.Colors.AMBER_800,
                            tooltip="Сохранить количество",
                            on_click=save_custom_nonalc,
                        ),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    spacing=4,
                ),
                ft.TextButton(
                    "Очистить отметку",
                    icon=ft.Icons.DELETE_OUTLINE,
                    on_click=lambda e: set_day_value("clear"),
                ),
            ],
            tight=True,
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=8,
            scroll=ft.ScrollMode.AUTO,
        ),
        actions_alignment=ft.MainAxisAlignment.CENTER,
    )
    page.overlay.append(dialog)

    def open_day_dialog(date_str, day_num):
        nonlocal selected_date
        selected_date = date_str
        alcohol_custom_input.value = ""
        nonalc_custom_input.value = ""
        dialog.title = ft.Text(f"{day_num} {months_ru[current_month].lower()}")
        dialog.open = True
        page.update()

    def update_ui():
        total_sober = 0
        total_nonalc = 0
        for value in records.values():
            kind, count = get_record_kind(value)
            if kind == "sober":
                total_sober += 1
            elif kind == "nonalcoholic":
                total_nonalc += count

        total_sober_text.value = f"{total_sober} дн."
        total_nonalc_text.value = f"Безалкогольного пива за всё время: {total_nonalc} шт."

        prefix = f"{current_year}-{current_month:02d}-"
        m_sober = 0
        m_alcohol = 0
        m_nonalc = 0
        for date_key, value in records.items():
            if not date_key.startswith(prefix):
                continue
            kind, count = get_record_kind(value)
            if kind == "sober":
                m_sober += 1
            elif kind == "alcohol":
                m_alcohol += count
            elif kind == "nonalcoholic":
                m_nonalc += count

        total_spent = CAN_PRICE * m_alcohol
        month_stats_sober.value = f"Без алкоголя: {m_sober} дн."
        month_stats_cans.value = f"Алкогольных банок: {m_alcohol} шт."
        month_stats_nonalc.value = f"Безалкогольного пива: {m_nonalc} шт."
        month_spent_formula.value = (
            f"{CAN_PRICE}р × {m_alcohol} банок = {total_spent} руб."
        )

        if total_spent < 1000:
            spent_color, status_msg = ft.Colors.GREEN_800, "всё хорошо"
        elif total_spent <= 3000:
            spent_color, status_msg = ft.Colors.GREEN_900, "всё хорошо"
        elif total_spent <= 5000:
            spent_color, status_msg = ft.Colors.AMBER_900, "обрати внимание на расходы"
        elif total_spent <= 10000:
            spent_color, status_msg = ft.Colors.RED_700, "расходы уже большие"
        else:
            spent_color, status_msg = ft.Colors.RED_900, "расходы очень большие"

        month_spent_formula.color = spent_color
        month_spent_status.color = spent_color
        month_spent_status.value = status_msg
        month_spent_status.size = 15 if total_spent > 10000 else 13
        month_label.value = f"{months_ru[current_month]} {current_year}"

        calendar_grid.controls.clear()
        days_header = ft.Row(
            [
                ft.Container(
                    ft.Text(day_name, weight=ft.FontWeight.BOLD,
                            color=ft.Colors.BLUE_GREY_900, size=12),
                    width=42,
                    alignment=ft.Alignment.CENTER,
                )
                for day_name in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]
            ],
            alignment=ft.MainAxisAlignment.CENTER,
            spacing=4,
        )
        calendar_grid.controls.append(days_header)

        for week in calendar.monthcalendar(current_year, current_month):
            row_controls = []
            for day in week:
                if day == 0:
                    row_controls.append(ft.Container(width=42, height=48))
                    continue

                date_str = f"{current_year}-{current_month:02d}-{day:02d}"
                value = records.get(date_str)
                kind, count = get_record_kind(value)

                if value is None:
                    bg = ft.Colors.with_opacity(0.48, ft.Colors.WHITE)
                    txt_color, sub_text = ft.Colors.BLUE_GREY_900, ""
                elif kind == "sober":
                    bg = ft.Colors.with_opacity(0.90, ft.Colors.GREEN_600)
                    txt_color, sub_text = ft.Colors.WHITE, "✓"
                elif kind == "nonalcoholic":
                    bg = ft.Colors.with_opacity(0.95, ft.Colors.AMBER_500)
                    txt_color, sub_text = ft.Colors.BLUE_GREY_900, f"БП {count}"
                elif kind == "alcohol":
                    bg = ft.Colors.with_opacity(0.90, ft.Colors.DEEP_ORANGE_500)
                    txt_color, sub_text = ft.Colors.WHITE, f"{count} б."
                else:
                    bg = ft.Colors.with_opacity(0.48, ft.Colors.WHITE)
                    txt_color, sub_text = ft.Colors.BLUE_GREY_900, "?"

                cell_content = ft.Column(
                    [
                        ft.Text(str(day), size=14, color=txt_color,
                                weight=ft.FontWeight.BOLD),
                        ft.Text(sub_text, size=9, color=txt_color)
                        if sub_text else ft.Container(height=0),
                    ],
                    alignment=ft.MainAxisAlignment.CENTER,
                    horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    spacing=0,
                )
                day_button = ft.Container(
                    content=cell_content,
                    width=42,
                    height=48,
                    bgcolor=bg,
                    border=ft.Border.all(1, ft.Colors.with_opacity(0.45, ft.Colors.WHITE)),
                    border_radius=12,
                    alignment=ft.Alignment.CENTER,
                    animate=ft.Animation(160, ft.AnimationCurve.EASE_OUT),
                    on_click=lambda e, d=date_str, dn=day: open_day_dialog(d, dn),
                    ink=True,
                )
                row_controls.append(day_button)

            calendar_grid.controls.append(
                ft.Row(row_controls, alignment=ft.MainAxisAlignment.CENTER, spacing=4)
            )
        page.update()

    def mark_today_sober(e):
        records[datetime.now().strftime("%Y-%m-%d")] = 0
        save_data(records)
        update_ui()

    def prev_month(e):
        nonlocal current_month, current_year
        current_month -= 1
        if current_month == 0:
            current_month, current_year = 12, current_year - 1
        update_ui()

    def next_month(e):
        nonlocal current_month, current_year
        current_month += 1
        if current_month == 13:
            current_month, current_year = 1, current_year + 1
        update_ui()

    # Fewer flakes and a slower refresh reduce CPU/network updates while keeping the effect.
    snowflakes = []
    snow_layer = ft.Stack(expand=True)
    for _ in range(24):
        flake = ft.Text(
            random.choice(["❄", "❅", "❆", "•"]),
            size=random.randint(10, 20),
            color=ft.Colors.with_opacity(random.uniform(0.60, 0.90), ft.Colors.WHITE),
            left=random.randint(0, 1100),
            top=random.randint(-50, 850),
        )
        snowflakes.append({
            "control": flake,
            "speed": random.uniform(1.0, 2.7),
            "drift": random.uniform(-0.45, 0.45),
        })
        snow_layer.controls.append(flake)

    async def animate_snow():
        while True:
            for item in snowflakes:
                flake = item["control"]
                flake.top += item["speed"]
                flake.left += item["drift"]
                if flake.top > 950:
                    flake.top = -20
                    flake.left = random.randint(0, 1100)
            try:
                snow_layer.update()
            except Exception:
                break
            await asyncio.sleep(0.07)

    def make_glass_container(content, padding=12, radius=18):
        return ft.Container(
            content=content,
            padding=padding,
            bgcolor=ft.Colors.with_opacity(0.38, ft.Colors.WHITE),
            blur=ft.Blur(12, 12, ft.BlurTileMode.CLAMP),
            border=ft.Border.all(1, ft.Colors.with_opacity(0.65, ft.Colors.WHITE)),
            border_radius=radius,
        )

    stats_column = ft.Column(
        [
            ft.Text("За этот месяц:", size=11, weight=ft.FontWeight.W_600,
                    color=ft.Colors.BLUE_GREY_800),
            month_stats_sober,
            month_stats_cans,
            month_stats_nonalc,
            ft.Divider(height=4, color=ft.Colors.with_opacity(0.4, ft.Colors.WHITE)),
            month_spent_formula,
            month_spent_status,
        ],
        spacing=3,
        horizontal_alignment=ft.CrossAxisAlignment.END,
    )
    top_bar = ft.Row(
        [ft.Container(expand=True), make_glass_container(stats_column, padding=12)],
        alignment=ft.MainAxisAlignment.END,
    )

    nav_row = ft.Row(
        [
            ft.IconButton(
                ft.Icons.ARROW_BACK_IOS,
                on_click=prev_month,
                icon_color=ft.Colors.BLUE_GREY_900,
                tooltip="Предыдущий месяц",
            ),
            month_label,
            ft.IconButton(
                ft.Icons.ARROW_FORWARD_IOS,
                on_click=next_month,
                icon_color=ft.Colors.BLUE_GREY_900,
                tooltip="Следующий месяц",
            ),
        ],
        alignment=ft.MainAxisAlignment.CENTER,
        vertical_alignment=ft.CrossAxisAlignment.CENTER,
    )

    main_card_content = ft.Column(
        [
            ft.Text("Всего дней без алкоголя:", size=15,
                    weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_GREY_900),
            total_sober_text,
            total_nonalc_text,
            ft.Button(
                "Сегодня без алкоголя",
                icon=ft.Icons.CHECK_CIRCLE,
                bgcolor=ft.Colors.GREEN_600,
                color=ft.Colors.WHITE,
                height=48,
                expand=True,
                on_click=mark_today_sober,
            ),
            ft.Divider(height=10, color=ft.Colors.with_opacity(0.4, ft.Colors.WHITE)),
            nav_row,
            calendar_grid,
        ],
        horizontal_alignment=ft.CrossAxisAlignment.CENTER,
        spacing=7,
    )
    glass_card = make_glass_container(main_card_content, padding=14, radius=24)
    main_content = ft.Container(
        padding=ft.Padding(12, 14, 12, 14),
        expand=True,
        content=ft.Column(
            [top_bar, glass_card],
            horizontal_alignment=ft.CrossAxisAlignment.CENTER,
            spacing=12,
            scroll=ft.ScrollMode.AUTO,
        ),
    )

    # Load the existing bg* image if present; a plain fallback prevents startup crashes.
    image_extensions = (".png", ".jpg", ".jpeg", ".webp")
    bg_candidates = sorted(
        name for name in os.listdir(BASE_DIR)
        if name.lower().startswith("bg") and name.lower().endswith(image_extensions)
    )
    if bg_candidates:
        image_path = os.path.join(BASE_DIR, bg_candidates[0])
        try:
            with open(image_path, "rb") as image_file:
                image_data = base64.b64encode(image_file.read()).decode("ascii")
            extension = os.path.splitext(image_path)[1].lower()
            mime_type = "image/jpeg" if extension in (".jpg", ".jpeg") else (
                "image/webp" if extension == ".webp" else "image/png"
            )
            winter_bg = ft.Container(
                expand=True,
                image=ft.DecorationImage(
                    src=f"data:{mime_type};base64,{image_data}",
                    fit=ft.BoxFit.COVER,
                ),
            )
        except OSError:
            winter_bg = ft.Container(expand=True, bgcolor=ft.Colors.BLUE_GREY_100)
    else:
        winter_bg = ft.Container(expand=True, bgcolor=ft.Colors.BLUE_GREY_100)

    page.add(ft.Stack([winter_bg, snow_layer, main_content], expand=True))
    update_ui()
    page.run_task(animate_snow)


is_hosted = "PORT" in os.environ

ft.run(
    main,
    view=ft.AppView.WEB_BROWSER,
    port=int(os.environ.get("PORT", 8550)),
    host="0.0.0.0" if is_hosted else "127.0.0.1"
)
