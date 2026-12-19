import flet as ft
import calendar
import json
import os
import random
import asyncio
import base64
from datetime import datetime
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "data.json")
CAN_PRICE = 150
def load_data():
    if os.path.exists(DATA_FILE):
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            if isinstance(data, dict):
                return data
    return {}
def save_data(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False)
def main(page: ft.Page):
    page.title = "Зимний календарь"
    page.theme_mode = ft.ThemeMode.LIGHT
    page.padding = 0
    records = load_data()
    now = datetime.now()
    current_year = now.year
    current_month = now.month
    months_ru = ["", "Январь", "Февраль", "Март", "Апрель", "Май", "Июнь", "Июль", "Август", "Сентябрь", "Октябрь", "Ноябрь", "Декабрь"]
    total_sober_text = ft.Text(size=38, weight=ft.FontWeight.BOLD, color=ft.Colors.GREEN_800)
    month_stats_sober = ft.Text(size=13, weight=ft.FontWeight.W_600, color=ft.Colors.GREEN_900)
    month_stats_cans = ft.Text(size=13, weight=ft.FontWeight.W_600, color=ft.Colors.DEEP_ORANGE_800)
    month_spent_formula = ft.Text(size=12, weight=ft.FontWeight.W_600)
    month_spent_status = ft.Text(size=13, weight=ft.FontWeight.BOLD)
    month_label = ft.Text(size=20, weight=ft.FontWeight.W_700, color=ft.Colors.BLUE_GREY_900)
    calendar_grid = ft.Column(spacing=8, horizontal_alignment=ft.CrossAxisAlignment.CENTER)
    selected_date = None
    custom_input = ft.TextField(label="Другое число банок", keyboard_type=ft.KeyboardType.NUMBER, width=200)
    def set_day_value(cans_count):
        if selected_date:
            if cans_count is None:
                records.pop(selected_date, None)
            else:
                records[selected_date] = int(cans_count)
            save_data(records)
            dialog.open = False
            update_ui()
    def save_custom(e):
        if custom_input.value and custom_input.value.isdigit():
            set_day_value(int(custom_input.value))
            custom_input.value = ""
    dialog = ft.AlertDialog(
        title=ft.Text("Отметить день"),
        content=ft.Column([
            ft.Text("Выберите результат за день:", size=14),
            ft.Button("Не пила (0 банок)", icon=ft.Icons.CHECK_CIRCLE, bgcolor=ft.Colors.GREEN_600, color=ft.Colors.WHITE, width=220, on_click=lambda e: set_day_value(0)),
            ft.Divider(height=10),
            ft.Text("Или сколько банок было:", size=13, color=ft.Colors.GREY_700),
            ft.Row([
                ft.Button("1", on_click=lambda e: set_day_value(1), width=48),
                ft.Button("2", on_click=lambda e: set_day_value(2), width=48),
                ft.Button("3", on_click=lambda e: set_day_value(3), width=48),
                ft.Button("4", on_click=lambda e: set_day_value(4), width=48),
            ], alignment=ft.MainAxisAlignment.CENTER),
            ft.Row([custom_input, ft.IconButton(ft.Icons.CHECK, icon_color=ft.Colors.GREEN_700, on_click=save_custom)], alignment=ft.MainAxisAlignment.CENTER),
            ft.TextButton("Очистить отметку", on_click=lambda e: set_day_value(None))
        ], tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=10)
    )
    page.overlay.append(dialog)
    def open_day_dialog(date_str, day_num):
        nonlocal selected_date
        selected_date = date_str
        custom_input.value = ""
        dialog.title = ft.Text(f"{day_num} {months_ru[current_month].lower()}")
        dialog.open = True
        page.update()
        def update_ui():
        total_sober = sum(1 for v in records.values() if v == 0)
        total_sober_text.value = f"{total_sober} дн."
        prefix = f"{current_year}-{current_month:02d}-"
        m_sober = sum(1 for k, v in records.items() if k.startswith(prefix) and v == 0)
        m_cans = sum(v for k, v in records.items() if k.startswith(prefix) and v > 0)
        total_spent = CAN_PRICE * m_cans
        month_stats_sober.value = f"Без алк: {m_sober} дн."
        month_stats_cans.value = f"Банок: {m_cans} шт."
        month_spent_formula.value = f"{CAN_PRICE}р х {m_cans} банок = {total_spent} руб потрачено"
        if total_spent < 1000:
            spent_color, status_msg = ft.Colors.GREEN_800, "все хорошо"
        elif total_spent <= 3000:
            spent_color, status_msg = ft.Colors.GREEN_900, "все хорошо"
        elif total_spent <= 5000:
            spent_color, status_msg = ft.Colors.AMBER_900, "все нормально"
        elif total_spent <= 10000:
            spent_color, status_msg = ft.Colors.RED_700, "это уже много"
        else:
            spent_color, status_msg = ft.Colors.RED_900, "Хватит"
        month_spent_formula.color = spent_color
        month_spent_status.color = spent_color
        month_spent_status.value = status_msg
        month_spent_status.size = 15 if total_spent > 10000 else 12
        month_label.value = f"{months_ru[current_month]} {current_year}"
        calendar_grid.controls.clear()
        days_header = ft.Row([ft.Container(ft.Text(d, size=12, weight=ft.FontWeight.BOLD, color=ft.Colors.BLUE_GREY_900), width=35, alignment=ft.Alignment.CENTER) for d in ["Пн", "Вт", "Ср", "Чт", "Пт", "Сб", "Вс"]], alignment=ft.MainAxisAlignment.CENTER, spacing=4)
        calendar_grid.controls.append(days_header)
        for week in calendar.monthcalendar(current_year, current_month):
            row_controls = []
            for day in week:
                if day == 0:
                    row_controls.append(ft.Container(width=35, height=42))
                else:
                    date_str = f"{current_year}-{current_month:02d}-{day:02d}"
                    val = records.get(date_str, None)
                    if val is None:
                        bg, txt_color, sub_text = ft.Colors.with_opacity(0.45, ft.Colors.WHITE), ft.Colors.BLUE_GREY_900, ""
                    elif val == 0:
                        bg, txt_color, sub_text = ft.Colors.with_opacity(0.85, ft.Colors.GREEN_600), ft.Colors.WHITE, "✓"
                    else:
                        bg, txt_color, sub_text = ft.Colors.with_opacity(0.85, ft.Colors.DEEP_ORANGE_500), ft.Colors.WHITE, f"{val} б."
                    cell_content = ft.Column([ft.Text(str(day), size=13, color=txt_color, weight=ft.FontWeight.BOLD), ft.Text(sub_text, size=9, color=txt_color) if sub_text else ft.Container(height=0)], alignment=ft.MainAxisAlignment.CENTER, horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=0)
                    btn = ft.Container(content=cell_content, width=35, height=42, bgcolor=bg, border=ft.Border.all(1, ft.Colors.with_opacity(0.5, ft.Colors.WHITE)), border_radius=10, alignment=ft.Alignment.CENTER, animate=ft.Animation(250, ft.AnimationCurve.EASE_OUT), on_click=lambda e, d=date_str, dn=day: open_day_dialog(d, dn), ink=True)
                    row_controls.append(btn)
            calendar_grid.controls.append(ft.Row(row_controls, alignment=ft.MainAxisAlignment.CENTER, spacing=4))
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
    snowflakes = []
    snow_layer = ft.Stack(expand=True)
    for _ in range(35):
        flake = ft.Text(random.choice(["❄", "❅", "❆", "•"]), size=random.randint(10, 20), color=ft.Colors.with_opacity(random.uniform(0.6, 0.95), ft.Colors.WHITE), left=random.randint(0, 500), top=random.randint(-50, 900))
        snowflakes.append({"control": flake, "speed": random.uniform(1.2, 3.0), "drift": random.uniform(-0.5, 0.5)})
        snow_layer.controls.append(flake)
    async def animate_snow():
        while True:
            for item in snowflakes:
                flake = item["control"]
                flake.top += item["speed"]
                flake.left += item["drift"]
                if flake.top > 950:
                    flake.top, flake.left = -20, random.randint(0, 500)
            try:
                snow_layer.update()
            except Exception:
                break
            await asyncio.sleep(0.03)
    top_bar = ft.Row([ft.Container(expand=True), ft.Container(content=ft.Column([ft.Text("За этот месяц:", size=11, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_GREY_800), month_stats_sober, month_stats_cans, ft.Divider(height=4, color=ft.Colors.with_opacity(0.4, ft.Colors.WHITE)), month_spent_formula, month_spent_status], spacing=2, horizontal_alignment=ft.CrossAxisAlignment.END), padding=10, bgcolor=ft.Colors.with_opacity(0.35, ft.Colors.WHITE), blur=ft.Blur(15, 15, ft.BlurTileMode.CLAMP), border=ft.Border.all(1.2, ft.Colors.with_opacity(0.65, ft.Colors.WHITE)), border_radius=16)])
    nav_row = ft.Row([ft.IconButton(ft.Icons.ARROW_BACK_IOS, on_click=prev_month, icon_color=ft.Colors.BLUE_GREY_900), month_label, ft.IconButton(ft.Icons.ARROW_FORWARD_IOS, on_click=next_month, icon_color=ft.Colors.BLUE_GREY_900)], alignment=ft.MainAxisAlignment.CENTER)
    glass_card = ft.Container(padding=12, border_radius=22, bgcolor=ft.Colors.with_opacity(0.32, ft.Colors.WHITE), blur=ft.Blur(18, 18, ft.BlurTileMode.CLAMP), border=ft.Border.all(1.5, ft.Colors.with_opacity(0.7, ft.Colors.WHITE)), shadow=ft.BoxShadow(spread_radius=1, blur_radius=20, color=ft.Colors.with_opacity(0.15, ft.Colors.BLACK)), content=ft.Column([ft.Text("Всего дней без алкоголя:", size=15, weight=ft.FontWeight.W_600, color=ft.Colors.BLUE_GREY_900), total_sober_text, ft.Button("Сегодня не пила (0)", icon=ft.Icons.CHECK_CIRCLE, bgcolor=ft.Colors.with_opacity(0.9, ft.Colors.GREEN_600), color=ft.Colors.WHITE, on_click=mark_today_sober), ft.Divider(height=10, color=ft.Colors.with_opacity(0.4, ft.Colors.WHITE)), nav_row, calendar_grid], horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=6))
    main_content = ft.Container(padding=10, expand=True, content=ft.Column([top_bar, glass_card], horizontal_alignment=ft.CrossAxisAlignment.CENTER, scroll=ft.ScrollMode.AUTO))
    img_file = [f for f in os.listdir(BASE_DIR) if f.startswith("bg")][0]
    with open(os.path.join(BASE_DIR, img_file), "rb") as img_f:
        b64_str = base64.b64encode(img_f.read()).decode("utf-8")
    winter_bg = ft.Container(expand=True, image=ft.DecorationImage(src=f"data:image/png;base64,{b64_str}", fit=ft.BoxFit.COVER))
    page.add(ft.Stack([winter_bg, snow_layer, main_content], expand=True))
    update_ui()
    page.run_task(animate_snow)
ft.run(main, view=ft.AppView.WEB_BROWSER, port=int(os.environ.get("PORT", 8550)), host="0.0.0.0")
