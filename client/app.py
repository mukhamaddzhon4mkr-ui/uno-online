import tkinter as tk
import base64
import math
import os
import tempfile
from tkinter import filedialog

from client import api
from client.ws_client import GameSocket
from client.ui_style import draw_gradient, round_rect, rotated_oval

WIDTH = 1000
HEIGHT = 620

BG_TOP = (0x12, 0x3A, 0x29)
BG_BOTTOM = (0x0C, 0x24, 0x19)

FIELD_BG = "#f4f6f8"
FIELD_BORDER = "#d5dde6"

GREEN = "#27ae60"
BLUE = "#2f5597"
RED = "#b42318"
GOLD = "#f2c744"
GREY = "#7a8a9a"
INK = "#1f2a37"

CARD_COLORS = {
    "red": "#d0342c",
    "yellow": "#f2b71d",
    "green": "#2f8f45",
    "blue": "#2a63b8",
    "black": "#1c1c1c"
}

VALUE_LABELS = {
    "skip": "Ø",
    "reverse": "↕",
    "draw2": "+2",
    "wild": "",
    "wild4": "+4"
}

COLOR_NAMES = {
    "red": "красный",
    "yellow": "жёлтый",
    "green": "зелёный",
    "blue": "синий"
}

class App(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("UNO Online")
        self.geometry(f"{WIDTH}x{HEIGHT}")
        self.resizable(False, False)
        self.configure(bg="#0c2419")

        self.canvas = tk.Canvas(self, width=WIDTH, height=HEIGHT, highlightthickness=0)
        self.canvas.pack(fill="both", expand=True)
        draw_gradient(self.canvas, WIDTH, HEIGHT, BG_TOP, BG_BOTTOM)

        self.widgets = []
        self.screen = "login"
        self.socket = None
        self.game_id = None
        self.room_code = ""
        self.table_state = None
        self.hand = []
        self.room_players = []
        self.table_status = None
        self.picked_index = -1
        self.username = ""
        self.nickname = ""
        self.avatar_b64 = None
        self.avatar_photos = {}

        self.bind("<Return>", self.on_enter)
        self.show_login()
        self.protocol("WM_DELETE_WINDOW", self.on_close)

    # Общее 

    def clear_screen(self):
        self.canvas.delete("screen")
        for widget in self.widgets:
            widget.destroy()
        self.widgets = []

    def add_widget(self, widget, **place):
        widget.place(**place)
        self.widgets.append(widget)

    def phone(self, text):
        return ("Segoe UI", text)

    def draw_logo(self):
        round_rect(self.canvas, 80, 130, 250, 350, 16, fill="#fbf8f1", outline="", tags="screen")
        round_rect(self.canvas, 86, 136, 244, 344, 12, fill="#d0342c", outline="", tags="screen")
        rotated_oval(self.canvas, 165, 240, 52, 78, -20, fill="#ffffff", outline="", tags="screen")
        self.canvas.create_text(165, 240, text="UNO", fill="#c0281f", font=("Segoe UI", 30, "bold"), angle=-20, tags="screen")
        self.canvas.create_text(80, 400, text="UNO Online", anchor="nw", fill="#ffffff", font=("Segoe UI", 32, "bold"), tags="screen")
        self.canvas.create_text(80, 452, text="игра по сети на двоих-четверых", anchor="nw", fill="#bcd8c8", font=("Segoe UI", 13), tags="screen")

    def canvas_button(self, x1, y1, x2, y2, text, fill, fg, tag, command, outline=""):
        round_rect(self.canvas, x1, y1, x2, y2, 10, fill=fill, outline=outline, width=1.5, tags=("screen", tag))
        self.canvas.create_text((x1 + x2) / 2, (y1 + y2) / 2, text=text, fill=fg, font=("Segoe UI", 12, "bold"), tags=("screen", tag))
        self.canvas.tag_bind(tag, "<Button-1>", command)

    def make_entry(self, x, y, show=None):
        entry = tk.Entry(self, font=("Segoe UI", 12), relief="flat", bg=FIELD_BG, highlightthickness=1, highlightbackground=FIELD_BORDER, highlightcolor=BLUE)
        if show is not None:
            entry.config(show=show)
        self.add_widget(entry, x=x, y=y, width=268, height=38)
        return entry

    def refresh_avatar(self):
        data, error = api.me()
        if error is not None:
            return
        self.username = data["username"]
        self.nickname = data.get("nickname") or data["username"]
        self.avatar_b64 = data.get("avatar")
        
    def load_avatar(self, size):
        if size in self.avatar_photos:
            return self.avatar_photos[size]
        
        try: 
            raw = base64.b64decode(self.avatar_b64)
            path = os.path.join(tempfile.gettempdir(), "uno_avatar.png")
            with open(path, "wb") as file:
                file.write(raw)
            
            image = tk.PhotoImage(file=path)
            step = max(1, int(max(image.width(), image.height()) / size))
            image = image.subsample(step, step)
            self.avatar_photos[size] = image
            return image
        except Exception:
            return None 
        
    def draw_avatar_icon(self, x, y, size):
        if self.avatar_b64 is not None:
            image = self.load_avatar(size) 
            if image is not None:
                self.canvas.create_image(x, y, image=image, tags="screen")
                return
            
        self.canvas.create_oval(x - size / 2, y - size / 2, x + size / 2, y + size / 2, fill="#4a5a6a", outline="", tags="screen")
        letter = "?"
        if self.nickname:
            letter = self.nickname[0].upper()
        self.canvas.create_text(x, y, text=letter, fill="#ffffff", font=("Segoe UI", 13, "bold"), tags="screen")
            
    def show_profile(self, event=None):
        self.clear_screen()
        self.screen="profile"
        
        self.draw_logo()
        round_rect(self.canvas, 520, 70, 880, 540, 18, fill="#ffffff", outline="", tags="screen")
        round_rect(self.canvas, 520, 70, 880, 86, 8, fill="#43b96a", outline="", tags="screen")
        self.canvas.create_rectangle(520, 80, 880, 86, fill="#43b96a", outline="", tags="screen")
        
        self.canvas.create_text(548, 110, text="Профиль", anchor="nw", fill=INK, font=("Segoe UI", 24, "bold"), tags="screen")
        self.canvas.create_text(548, 152, text="Ник и фото видят другие игроки", anchor="nw", fill=GREY, font=("Segoe UI", 11), tags="screen")

        self.draw_avatar_icon(700, 212, 90)
        self.canvas.create_text(700, 272, text="фото до 500 КБ, PNG", fill="#9aa9b8", font=("Segoe UI", 9), tags="screen")

        self.canvas.create_text(548, 292, text="Ник", anchor="nw", fill="#4a5a6a", font=("Segoe UI", 10, "bold"), tags="screen")
        self.profile_username = self.make_entry(548, 310)
        self.profile_username.insert(0, self.nickname)

        self.error_item = self.canvas.create_text(548, 366, text="", anchor="nw", fill=RED, font=("Segoe UI", 10), tags="screen")

        self.canvas_button(548, 390, 700, 440, "Выбрать фото", "#ffffff", BLUE, "photo_btn", self.choose_avatar, outline="#c9d3e3")
        self.canvas_button(712, 390, 852, 440, "Сохранить", GREEN, "#ffffff", "save_btn", self.save_profile)
        self.canvas_button(548, 456, 852, 500, "Назад", "#ffffff", BLUE, "back_btn", self.close_profile, outline="#c9d3e3")

        self.profile_username.focus_set()
    
    def choose_avatar(self, event=None):
        path = filedialog.askopenfilename(filetypes=[("Картинка PNG", "*.png")])
        if not path: 
            return
        
        with open(path, "rb") as file:
            raw = file.read()
            
        if len(raw) > 500 * 1024:
            self.show_error("Файл больше 500 КБ, выбери поменьше")
            return
        
        name = self.profile_username.get().strip()
        self.avatar_b64 = base64.b64encode(raw).decode("utf-8")
        self.avatar_photos = {}
        self.show_profile()
        
        self.profile_username.delete(0, "end")
        self.profile_username.insert(0, name)
        self.show_error("Фото выбрано, нажми Сохранить")
    
    def save_profile(self, event=None):
        nickname = self.profile_username.get().strip()
        if len(nickname) < 2:
            self.show_error("Ник минимум 2 символа")
            return
        
        data, error = api.update_profile(nickname, self.avatar_b64)
        if error is not None:
            self.show_error(error)
            return
        
        self.username = data["username"]
        self.nickname = data["nickname"]
        self.avatar_b64 = data["avatar"]
        self.avatar_photos = {}
        self.show_lobby(self.nickname)
        self.show_status("Профиль сохранён")

    def close_profile(self, event=None):
        self.show_lobby(self.nickname)
        
    @staticmethod
    def short_name(name):
        if len(name) > 12:
            return name[:12] + "…"
        return name
    
    # Экран входа 
    def show_login(self, event=None):
        self.clear_screen()
        self.screen = "login"

        self.draw_logo()
        round_rect(self.canvas, 520, 70, 880, 540, 18, fill="#ffffff", outline="", tags="screen")
        round_rect(self.canvas, 520, 70, 880, 86, 8, fill="#43b96a", outline="", tags="screen")
        self.canvas.create_rectangle(520, 80, 880, 86, fill="#43b96a", outline="", tags="screen")

        self.canvas.create_text(548, 110, text="Вход", anchor="nw", fill=INK, font=("Segoe UI", 24, "bold"), tags="screen")
        self.canvas.create_text(548, 152, text="Войди или создай новый аккаунт", anchor="nw", fill=GREY, font=("Segoe UI", 11), tags="screen")

        self.canvas.create_text(548, 190, text="Логин", anchor="nw", fill="#4a5a6a", font=("Segoe UI", 10, "bold"), tags="screen")
        self.username_entry = self.make_entry(548, 208)

        self.canvas.create_text(548, 264, text="Пароль", anchor="nw", fill="#4a5a6a", font=("Segoe UI", 10, "bold"), tags="screen")
        self.password_entry = self.make_entry(548, 282, show="*")

        # Глазик
        self.canvas.create_oval(822, 293, 846, 311, outline="#8a94a6", width=1.5, tags=("screen", "eye"))
        self.canvas.create_oval(828, 298, 840, 306, fill="#8a94a6", outline="", tags=("screen", "eye"))
        self.eye_line = self.canvas.create_line(820, 313, 848, 291, fill="#8a94a6", width=1.5, tags=("screen", "eye"))
        self.canvas.tag_bind("eye", "<Button-1>", self.toggle_password)

        self.error_item = self.canvas.create_text(548, 334, text="", anchor="nw", fill=RED, font=("Segoe UI", 10), tags="screen")

        self.canvas_button(548, 356, 852, 408, "Войти", GREEN, "#ffffff", "login_btn", self.do_login)
        self.canvas_button(548, 420, 852, 466, "Регистрация", "#ffffff", BLUE, "reg_btn", self.open_register, outline="#c9d3e3")

        self.username_entry.focus_set()

    def toggle_password(self, event=None):
        if self.password_entry.cget("show") == "*":
            self.password_entry.config(show="")
            self.canvas.itemconfig(self.eye_line, state="hidden")
        else:
            self.password_entry.config(show="*")
            self.canvas.itemconfig(self.eye_line, state="normal")

    def toggle_reg_password(self, event=None):
        if self.reg_password.cget("show") == "*":
            self.reg_password.config(show="")
            self.canvas.itemconfig(self.reg_eye1_line, state="hidden")
        else:
            self.reg_password.config(show="*")
            self.canvas.itemconfig(self.reg_eye1_line, state="normal")

    def toggle_reg_repeat(self, event=None):
        if self.reg_repeat.cget("show") == "*":
            self.reg_repeat.config(show="")
            self.canvas.itemconfig(self.reg_eye2_line, state="hidden")
        else:
            self.reg_repeat.config(show="*")
            self.canvas.itemconfig(self.reg_eye2_line, state="normal")
    
    def do_login(self, event=None):
        username = self.username_entry.get().strip()
        password = self.password_entry.get()

        if not username or not password:
            self.show_error("Заполни логин и пароль")
            return

        data, error = api.login(username, password)
        if error is not None:
            self.show_error(error)
            return

        self.show_lobby(data.get("nickname") or data["username"])

    # экран регистрации 

    def open_register(self, event=None):
        self.clear_screen()
        self.screen = "register"

        self.draw_logo()
        round_rect(self.canvas, 520, 40, 880, 580, 18, fill="#ffffff", outline="", tags="screen")
        round_rect(self.canvas, 520, 40, 880, 56, 8, fill="#43b96a", outline="", tags="screen")
        self.canvas.create_rectangle(520, 50, 880, 56, fill="#43b96a", outline="", tags="screen")

        self.canvas.create_text(548, 78, text="Регистрация", anchor="nw", fill=INK, font=("Segoe UI", 22, "bold"), tags="screen")
        self.canvas.create_text(548, 118, text="Создай аккаунт для игры", anchor="nw", fill=GREY, font=("Segoe UI", 11), tags="screen")

        self.canvas.create_text(548, 156, text="Логин", anchor="nw", fill="#4a5a6a", font=("Segoe UI", 10, "bold"), tags="screen")
        self.reg_username = self.make_entry(548, 174)

        self.canvas.create_text(548, 230, text="Пароль", anchor="nw", fill="#4a5a6a", font=("Segoe UI", 10, "bold"), tags="screen")
        self.reg_password = self.make_entry(548, 248, show="*")

        self.canvas.create_text(548, 304, text="Повтори пароль", anchor="nw", fill="#4a5a6a", font=("Segoe UI", 10, "bold"), tags="screen")
        self.reg_repeat = self.make_entry(548, 322, show="*")

        self.canvas.create_oval(822, 259, 846, 277, outline="#8a94a6", width=1.5, tags=("screen", "reg_eye1"))
        self.canvas.create_oval(828, 264, 840, 272, fill="#8a94a6", outline="", tags=("screen", "reg_eye1"))
        self.reg_eye1_line = self.canvas.create_line(820, 279, 848, 257, fill="#8a94a6", width=1.5, tags=("screen", "reg_eye1"))
        self.canvas.tag_bind("reg_eye1", "<Button-1>", self.toggle_reg_password)

        self.canvas.create_oval(822, 333, 846, 351, outline="#8a94a6", width=1.5, tags=("screen", "reg_eye2"))
        self.canvas.create_oval(828, 338, 840, 346, fill="#8a94a6", outline="", tags=("screen", "reg_eye2"))
        self.reg_eye2_line = self.canvas.create_line(820, 353, 848, 331, fill="#8a94a6", width=1.5, tags=("screen", "reg_eye2"))
        self.canvas.tag_bind("reg_eye2", "<Button-1>", self.toggle_reg_repeat)

        self.error_item = self.canvas.create_text(548, 378, text="", anchor="nw", fill=RED, font=("Segoe UI", 10), tags="screen")

        self.canvas_button(548, 404, 852, 456, "Создать аккаунт", GREEN, "#ffffff", "create_btn", self.do_register)
        self.canvas_button(548, 468, 852, 514, "Назад", "#ffffff", BLUE, "back_btn", self.show_login, outline="#c9d3e3")

        self.reg_username.focus_set()

    def do_register(self, event=None):
        username = self.reg_username.get().strip()
        password = self.reg_password.get()
        repeat = self.reg_repeat.get()

        if len(username) < 2:
            self.show_error("Логин минимум 2 символа")
            return
        if len(password) < 4:
            self.show_error("Пароль минимум 4 символа")
            return
        if password != repeat:
            self.show_error("Пароли не совпадают")
            return

        data, error = api.register(username, password)
        if error is not None:
            self.show_error(error)
            return

        data, error = api.login(username, password)
        if error is not None:
            self.show_error(error)
            return

        self.show_lobby(data.get("nickname") or data["username"])

    # Экран лобби 
    def show_lobby(self, nickname, event=None):
        self.clear_screen()
        self.screen = "lobby"
        self.nickname = nickname
        self.games_shown = []
        self.refresh_avatar()
        
        
        # Шапка
        self.canvas.create_rectangle(0, 0, WIDTH, 64, fill="#2c3e50", outline="", tags="screen")
        round_rect(self.canvas, 24, 14, 62, 50, 7, fill="#d0342c", outline="", tags="screen")
        self.canvas.create_text(43, 32, text="UNO", fill="#ffffff", font=("Segoe UI", 9, "bold"), tags="screen")
        self.canvas.create_text(78, 32, text="UNO Online", anchor="w", fill="#ffffff", font=("Segoe UI", 15, "bold"), tags="screen")
        
        self.draw_avatar_icon(796, 32, 30)
        self.canvas.create_text(818, 32, text=self.short_name(nickname), anchor="w", fill="#ffffff", font=("Segoe UI", 11, "bold"), tags="screen")
        self.canvas.create_text(930, 32, text="выйти", anchor="e", fill="#b9c6d6", font=("Segoe UI", 11), tags=("screen", "logout"))
        self.canvas.tag_bind("logout", "<Button-1>", self.do_logout)
        
        # Загаловок
        self.canvas.create_text(60, 96, text="Лобби", anchor="w", fill="#ffffff", font=("Segoe UI", 26, "bold"), tags="screen")
        self.count_item = self.canvas.create_text(180, 98, text="", anchor="w", fill="#8fe0a8", font=("Segoe UI", 11, "bold"), tags="screen")
        
        # Левая панель
        round_rect(self.canvas, 60, 136, 700, 556, 18, fill="#ffffff", outline="", tags="screen")
        self.canvas.create_text(84, 168, text="Открытые игры", anchor="nw", fill=INK, font=("Segoe UI", 16, "bold"), tags="screen")
        self.canvas.create_text(84, 196, text="Список обновляется кнопкой справа", anchor="nw", fill=GREY, font=("Segoe UI", 10), tags="screen")

        self.canvas.create_text(100, 228, text="Комната", anchor="nw", fill="#9aa9b8", font=("Segoe UI", 9, "bold"), tags="screen")
        self.canvas.create_text(184, 228, text="Хозяин", anchor="nw", fill="#9aa9b8", font=("Segoe UI", 9, "bold"), tags="screen")
        self.canvas.create_text(356, 228, text="Игроки", anchor="nw", fill="#9aa9b8",  font=("Segoe UI", 9, "bold"), tags="screen")
        self.canvas.create_text(446, 228, text="Статус", anchor="nw", fill="#9aa9b8", font=("Segoe UI", 9, "bold"), tags="screen")
        self.canvas.create_line(84, 244, 676, 244, fill="#e9eef4", tags="screen")

        # Правая панель
        round_rect(self.canvas, 720, 136, 940, 556, 18, fill="#ffffff", outline="", tags="screen")
        self.canvas.create_text(744, 168, text="Новая игра", anchor="nw", fill=INK, font=("Segoe UI", 14, "bold"), tags="screen")
        self.canvas_button(744, 196, 916, 248, "Создать игру", GREEN, "#ffffff", "create_game_btn", self.create_game)

        self.canvas.create_line(744, 270, 916, 270, fill="#e9eef4", tags="screen")

        self.canvas.create_text(744, 292, text="По коду комнаты", anchor="nw", fill="#4a5a6a",  font=("Segoe UI", 10, "bold"), tags="screen")
        self.code_entry = tk.Entry(self, font=("Segoe UI", 12), relief="flat", bg=FIELD_BG, highlightthickness=1, highlightbackground=FIELD_BORDER, highlightcolor=BLUE)
        self.add_widget(self.code_entry, x=744, y=310, width=172, height=36)

        self.canvas_button(744, 358, 916, 400, "Войти по коду", "#ffffff", BLUE, "join_code_btn", self.join_by_code, outline="#c9d3e3")
        self.canvas_button(744, 412, 916, 454, "Обновить список", "#ffffff", "#4a5a6a", "refresh_btn", self.refresh_games, outline="#c9d3e3")
        self.canvas_button(744, 466, 916, 508, "Профиль", "#ffffff", BLUE, "profile_btn", self.show_profile, outline="#c9d3e3")
        
        self.canvas.create_text(744, 530, text="Открытых игр:", anchor="nw", fill=GREY, font=("Segoe UI", 10), tags="screen")
        self.open_count_item = self.canvas.create_text(842, 530, text="0", anchor="nw", fill=INK, font=("Segoe UI", 10, "bold"), tags="screen")

        self.status_item = self.canvas.create_text(60, 582, text="", anchor="w", fill="#dfe8f2", font=("Segoe UI", 11),tags="screen")
        self.refresh_games()
        
    def draw_rooms(self, games):
        # Строки
        for i in range(4):
            self.canvas.delete(f"room{i}")

        self.games_shown = games[:4]

        for i in range(len(self.games_shown)):
            game = self.games_shown[i]
            y = 252 + i * 72
            tags = ("screen", f"room{i}")

            self.canvas.create_rectangle(84, y, 676, y + 64, fill="#fbfcfe" if i % 2 else "#ffffff", outline="#e6ecf3", tags=tags)

            round_rect(self.canvas, 100, y + 14, 168, y + 50, 8, fill="#1f2a37", outline="", tags=tags)
            self.canvas.create_text(134, y + 32, text=game["room_code"], fill="#ffffff", font=("Segoe UI", 11, "bold"), tags=tags)

            self.canvas.create_text(184, y + 22, text=game["host"], anchor="w", fill=INK, font=("Segoe UI", 11, "bold"), tags=tags)
            self.canvas.create_text(184, y + 42, text="хозяин комнаты", anchor="w", fill="#9aa9b8", font=("Segoe UI", 9), tags=tags)

            self.canvas.create_text(356, y + 22, text=f"{game['players']} из 4", anchor="w", fill="#4a5a6a", font=("Segoe UI", 9, "bold"), tags=tags)
            for d in range(4):
                color = "#2f8f45" if d < game["players"] else "#dfe6ee"
                self.canvas.create_oval(356 + d * 16, y + 40, 366 + d * 16, y + 50, fill=color, outline="", tags=tags)

            if game["status"] == "waiting":
                chip_text, chip_bg, chip_fg = "ждём", "#fff5d6", "#8a6100"
            else:
                chip_text, chip_bg, chip_fg = "идёт", "#eef1f5", "#667085"

            round_rect(self.canvas, 446, y + 18, 570, y + 46, 14, fill=chip_bg, outline="", tags=tags)
            self.canvas.create_text(508, y + 32, text=chip_text, fill=chip_fg, font=("Segoe UI", 10, "bold"), tags=tags)

            round_rect(self.canvas, 584, y + 14, 668, y + 50, 10, fill=GREEN, outline="", tags=tags + ("join_row",))
            self.canvas.create_text(626, y + 32, text="Войти", fill="#ffffff", font=("Segoe UI", 11, "bold"), tags=tags + ("join_row",))

        self.canvas.tag_bind("join_row", "<Button-1>", self.join_row)
        self.canvas.itemconfig(self.count_item, text=f"{len(games)} игры")
        self.canvas.itemconfig(self.open_count_item, text=str(len(games)))
        
    def refresh_games(self, event=None):
        games, error = api.list_games()
        if error is not None:
            self.show_status(error)
            return
        
        self.draw_rooms(games)
        self.show_status(f"Открытых игр: {len(games)}")
        
    def join_row(self, event=None):
        if event is None:
            return
        
        index = (event.y - 252) // 72
        if index < 0 or index >= len(self.games_shown):
            return
        
        game = self.games_shown[index]
        self.open_table(game["id_games"], game["room_code"])
    
    def join_by_code(self, event=None):
        code = self.code_entry.get().strip().upper()
        
        if not code:
            self.show_status("Введите код комнаты")
            return
        
        games, error = api.list_games()
        if error is not None:
            self.show_status(error)
            return
        
        for game in games:
            if game["room_code"] == code:
                self.open_table(game["id_games"], game["room_code"])
                return
        
        self.show_status("Комната с таким кодом не найдена")
        
    def create_game(self, event=None):
        game, error = api.create_game()
        if error is not None:
            self.show_status(error)
            return
        
        self.open_table(game["id_games"], game["room_code"])
    
    def do_logout(self, event=None):
        api.logout()
        self.show_login()
        
    def show_status(self, text):
        self.canvas.itemconfig(self.status_item, text=text)
    
    def draw_card(self, x, y, w, h, color, label, raised=False, extra=()):
        tags = ("screen", "card")
        for one in extra:
            tags = tags +(one,)
        fill = CARD_COLORS.get(color, "#1c1c1c")
        
        self.canvas.create_rectangle(x + 4, y + 6, x + w + 4, y + h + 6, fill="#1d5c3d", outline="", tags=tags)
        self.canvas.create_rectangle(x, y, x + w, y + h, fill="#fbf8f1", outline="", tags=tags)
        self.canvas.create_rectangle(x + 3, y + 3, x + w - 3, y + h - 3, fill=fill, outline="", tags=tags)
        
        rotated_oval(self.canvas, x + w / 2, y + h / 2, w * 0.32, h * 0.28, -20, fill="#ffffff", outline="", tags=tags)
        
        if color == "black":
            size = int(w * 0.17)
            cx = x + w / 2 - size
            cy = y + h / 2 - size
            self.canvas.create_rectangle(cx, cy, cx + size, cy + size, fill="#d0342c", outline="#ffffff", tags=tags)
            self.canvas.create_rectangle(cx + size, cy, cx + 2 * size, cy + size, fill="#f2b71d", outline="#ffffff", tags=tags)
            self.canvas.create_rectangle(cx, cy + size, cx + size, cy + 2 * size, fill="#2f8f45", outline="#ffffff", tags=tags)
            self.canvas.create_rectangle(cx + size, cy + size, cx + 2 * size, cy + 2 * size, fill = "#2a63b8", outline="#ffffff", tags=tags)
        else:
            size = int(h * 0.34) if len(label) <= 2 else int (h * 0.20)
            self.canvas.create_text(x + w / 2, y + h / 2, text=label, fill=fill, font=("Segoe UI", size, "bold"), tags=tags)
            
        if raised:
            self.canvas.create_rectangle(x - 2, y - 2, x + w + 2, y + h + 2, outline="#ffe37a", width=2, tags = tags)

    def draw_back(self, x, y, w, h):
        # рубашка: светлая рамка, чёрное поле и красный овал UNO
        tags = ("screen", "card")
        self.canvas.create_rectangle(x + 4, y + 5, x + w + 4, y + h + 5, fill="#1d5c3d", outline="", tags=tags)
        self.canvas.create_rectangle(x, y, x + w, y + h, fill="#f6f3ea", outline="", tags=tags)
        self.canvas.create_rectangle(x + 3, y + 3, x + w - 3, y + h - 3, fill="#1b1b1b", outline="", tags=tags)
        rotated_oval(self.canvas, x + w / 2, y + h / 2, w * 0.33, h * 0.26, -20, fill="#d0342c", outline="", tags=tags)
        self.canvas.create_text(x + w / 2, y + h / 2, text="UNO", fill="#ffffff", font=("Segoe UI", max(6, int(w * 0.19)), "bold"), angle=-20, tags=tags)

    def draw_direction(self, direction):
        # дуга со стрелкой показывает, в какую сторону идёт ход
        bbox = (350, 190, 650, 310)
        if direction == 1:
            start, extent = 160, -140
        else:
            start, extent = 20, 140

        self.canvas.create_arc(bbox[0], bbox[1], bbox[2], bbox[3], start=start, extent=extent,
                               style="arc", outline=GOLD, width=5, dash=(12, 9), tags="screen")

        # наконечник в конце дуги
        angle = start + extent
        rad = math.radians(angle)
        cx = (bbox[0] + bbox[2]) / 2
        cy = (bbox[1] + bbox[3]) / 2
        rx = (bbox[2] - bbox[0]) / 2
        ry = (bbox[3] - bbox[1]) / 2

        px = cx + rx * math.cos(rad)
        py = cy - ry * math.sin(rad)

        step = 1
        if extent < 0:
            step = -1

        tx = -rx * math.sin(rad) * step
        ty = -ry * math.cos(rad) * step
        length = math.sqrt(tx * tx + ty * ty)
        tx = tx / length
        ty = ty / length

        self.canvas.create_polygon(
            px + tx * 14, py + ty * 14,
            px - tx * 6 - ty * 8, py - ty * 6 + tx * 8,
            px - tx * 6 + ty * 8, py - ty * 6 - tx * 8,
            fill=GOLD, outline="", tags="screen")

    @staticmethod
    def cards_word(count):
        # 1 карта, 2 карты, 5 карт
        if count % 10 == 1 and count % 100 != 11:
            return "карта"
        if count % 10 in (2, 3, 4) and count % 100 not in (12, 13, 14):
            return "карты"
        return "карт"

    def draw_player(self, x, y, name, count, cards_on_right=True):
        tags = ("screen", "player")

        # рубашки веером
        shown = count
        if shown > 4:
            shown = 4
        if cards_on_right:
            start_x = x + 44
        else:
            start_x = x - 44 - shown * 18

        for i in range(shown):
            self.draw_back(start_x + i * 18, y - 36 + i * 2, 44, 62)

        # аватар с первой буквой
        self.canvas.create_oval(x - 30, y - 30, x + 30, y + 30, fill="#eef3f7", outline="#ffffff", width=2, tags=tags)
        self.canvas.create_text(x, y + 1, text=name[0].upper(), fill="#22303f", font=("Segoe UI", 17, "bold"), tags=tags)

        # плашка с ником
        round_rect(self.canvas, x - 72, y + 38, x + 72, y + 62, 12, fill="#26303b", outline="", tags=tags)
        self.canvas.create_text(x, y + 50, text=self.short_name(name), fill="#ffffff", font=("Segoe UI", 10, "bold"), tags=tags)

        # плашка с числом карт
        round_rect(self.canvas, x - 48, y + 68, x + 48, y + 90, 11, fill="#2f6b4a", outline="", tags=tags)
        self.canvas.create_text(x, y + 79, text=f"{count} {self.cards_word(count)}", fill="#cfe9d7", font=("Segoe UI", 10, "bold"), tags=tags)
        
    def open_table(self, game_id, room_code):
        token = api.get_token()
        if token is None:
            self.show_status("Сначала войдите")
            return
        
        self.game_id = game_id
        self.room_code = room_code
        self.table_state = None 
        self.hand = []
        self.room_players = []
        self.table_state = None
        
        self.socket = GameSocket(game_id, token)
        self.socket.connect()
        
        self.show_table()
        self.after(100, self.read_socket)
    
    def read_socket(self):
        if self.socket is None:
            return
        while not self.socket.queue.empty():
            message = self.socket.queue.get()
            self.handle_message(message)
        self.after(100, self.read_socket)
        
    def handle_message(self, message):
        kind = message.get("type")
        
        if kind == "room":
            self.room_players = message["players"]
            if self.screen == "table":
                self.show_table()
            
        elif kind == "state":
            self.table_state = message["state"]
            self.hand = message["hand"]
            if self.screen == "table":
                self.show_table()
        
        elif kind == "error":
            self.set_status(message["message"])
            
        elif kind == "closed":
            self.socket = None
            if self.screen == "table":
                self.show_lobby(self.nickname)
                self.show_status("Соединение с сервером потеряно")
                

    def set_status(self, text):
        if self.screen == "lobby":
            self.show_status(text)
        elif self.table_status is not None:
            self.canvas.itemconfig(self.table_status, text=text)
            
    def is_host(self):
        return len(self.room_players) > 0 and self.room_players[0] == self.nickname
                
    def show_table(self, event=None):
        self.clear_screen()
        self.screen = "table"
        self.table_status = None

        self.canvas.create_rectangle(0, 0, WIDTH, HEIGHT, fill="#2f7d4f", outline="", tags="screen")
        self.canvas.create_oval(90, 70, 910, 580, outline="#378a58", width=36, tags="screen")

        self.canvas.create_rectangle(0, 0, WIDTH, 56, fill="#1f2a37", outline="", tags="screen")

        # плашка с кодом комнаты по центру
        round_rect(self.canvas, 400, 14, 600, 44, 15, fill="#26303b", outline="#3a4552", tags="screen")
        self.canvas.create_text(500, 29, text=f"комната {self.room_code}", fill="#e6edf5", font=("Segoe UI", 11, "bold"), tags="screen")

        # ник справа
        self.draw_avatar_icon(806, 28, 28)
        self.canvas.create_text(828, 28, text=self.short_name(self.nickname), anchor="w", fill="#ffffff", font=("Segoe UI", 11, "bold"), tags="screen")
        self.canvas.create_text(980, 28, text="выйти", anchor="e", fill="#b9c6d6", font=("Segoe UI", 11), tags=("screen", "leave"))
        self.canvas.tag_bind("leave", "<Button-1>", self.show_lobby_again)

        if self.table_state is None:
            self.draw_waiting()
        else:
            self.draw_table()

    def draw_waiting(self):
        self.canvas.create_text(500, 240, text="Ждём игроков", fill="#ffffff", font=("Segoe UI", 24, "bold"), tags="screen")

        y = 300
        for name in self.room_players:
            self.canvas.create_text(500, y, text=name, fill="#dfe8f2", font=("Segoe UI", 14), tags="screen")
            y += 28

        if self.is_host() and len(self.room_players) >= 2:
            self.canvas_button(400, 440, 600, 492, "Начать игру", GREEN, "#ffffff", "start_btn", self.send_start)

        self.table_status = self.canvas.create_text(500, 520, text="", fill="#e6f0e9", font=("Segoe UI", 12), tags="screen")

    def draw_table(self):
        state = self.table_state
        players = state["players"]

        others = []
        for player in players:
            if player["name"] != self.nickname:
                others.append(player)

        # соперники: верх, слева, справа
        places = [(500, 96, True), (120, 290, True), (880, 290, False)]
        for i in range(len(others)):
            if i < len(places):
                place = places[i]
                self.draw_player(place[0], place[1], others[i]["name"], others[i]["count"], place[2])

        self.draw_direction(state["direction"])

        # колода из трёх рубашек со счётчиком
        for i in range(3):
            self.draw_back(286 + i * 5, 240 + i * 4, 100, 140)

        self.canvas.create_oval(326, 298, 366, 338, fill="#26303b", outline="#ffffff", width=2, tags="screen")
        self.canvas.create_text(346, 318, text=str(state["deck"]), fill="#ffffff", font=("Segoe UI", 14, "bold"), tags="screen")
        self.canvas.create_text(346, 402, text="Колода", fill="#dfe8f2", font=("Segoe UI", 10, "bold"), tags="screen")

        # верхняя карта
        top = state["top"]
        label = VALUE_LABELS.get(top["value"], top["value"])
        self.draw_card(430, 232, 100, 145, top["color"], label)
        self.canvas.create_text(480, 402, text="Сброс", fill="#dfe8f2", font=("Segoe UI", 10, "bold"), tags="screen")

        # цвет, которым нужно ходить
        color = state["color"]
        self.canvas.create_oval(556, 288, 578, 310, fill=CARD_COLORS[color], outline="#ffffff", width=2, tags="screen")
        self.canvas.create_text(586, 299, text=COLOR_NAMES[color], anchor="w", fill="#ffffff", font=("Segoe UI", 11, "bold"), tags="screen")

        current = players[state["turn"]]
        pending = state.get("pending")

        if state["finished"]:
            status_text = f"Победил {state['winner']}"
        elif pending == self.nickname:
            status_text = "Скажи UNO, пока не сходил следующий"
        elif pending is not None:
            status_text = f"{pending} не сказал UNO - жми UNO, чтобы поймать"
        elif current["name"] == self.nickname:
            status_text = "Твой ход"
        else:
            status_text = "Ждём хода соперника"

        # плашка со статусом
        round_rect(self.canvas, 300, 418, 700, 446, 14, fill="#26303b", outline="", tags="screen")
        self.table_status = self.canvas.create_text(500, 432, text=status_text, fill="#e6f0e9", font=("Segoe UI", 11), tags="screen")

        self.draw_hand()

        self.canvas_button(30, 470, 200, 516, "Взять карту", GREEN, "#ffffff", "draw_btn", self.send_draw)
        self.canvas_button(30, 520, 200, 572, "Пас", "#ffffff", "#4a5a6a", "pass_btn", self.send_pass, outline="#c9d3e3")

        self.canvas.create_oval(862, 496, 958, 592, fill="#c0281f", outline="#ffffff", width=4, tags=("screen", "uno"))
        self.canvas.create_text(910, 552, text="UNO", fill="#ffffff", font=("Segoe UI", 18, "bold"), tags=("screen", "uno"))
        self.canvas.tag_bind("uno", "<Button-1>", self.send_uno) 
    
    def draw_hand(self):
        for i in range(len(self.hand)):
            self.canvas.delete(f"hcard{i}")

        count = len(self.hand)
        step = 64
        card_w = 78
        card_h = 112
        start_x = (WIDTH - (step * (count - 1) + card_w)) / 2

        for i in range(count):
            card = self.hand[i]
            x = start_x + i * step
            card_label = VALUE_LABELS.get(card["value"], card["value"])
            self.draw_card(x, 462, card_w, card_h, card["color"], card_label, extra=(f"hcard{i}",))
            self.canvas.tag_bind(f"hcard{i}", "<Button-1>", self.click_card)

    def click_card(self, event=None):
        tags = self.canvas.gettags("current")
        index = -1
        for tag in tags:
            if tag.startswith("hcard"):
                index = int(tag[5:])

        if index < 0:
            return

        card = self.hand[index]
        if card["color"] == "black":
            self.picked_index = index
            self.draw_picker()
            self.set_status("Выбери цвет для дикой карты")
        else:
            self.send_to_server({"type": "play", "index": index})

    def draw_picker(self):
        self.canvas.delete("picker")
        x = 300
        for color in ["red", "yellow", "green", "blue"]:
            self.canvas.create_oval(x, 380, x + 36, 416, fill=CARD_COLORS[color], outline="#ffffff", width=2, tags=("screen", "picker", f"pick_{color}"))
            self.canvas.tag_bind(f"pick_{color}", "<Button-1>", self.pick_color)
            x += 48
    
    def pick_color(self, event=None):
        tags = self.canvas.gettags("current")
        color = None
        for tag in tags:
            if tag.startswith("pick_"):
                color = tag[5:]

        if color is None:
            return

        self.canvas.delete("picker")
        self.send_to_server({"type": "play", "index": self.picked_index, "color": color})
        
    def show_color(self):
        self.canvas.itemconfig(self.color_dot, fill=CARD_COLORS[self.table_color])
        self.canvas.itemconfig(self.color_label, text=COLOR_NAMES[self.table_color])
                
    def send_start(self, event=None):
        self.send_to_server({"type": "start"})

    def send_draw(self, event=None):
        self.send_to_server({"type": "draw"})

    def send_pass(self, event=None):
        self.send_to_server({"type": "pass"})

    def send_uno(self, event=None):
        self.send_to_server({"type": "uno"})
    
    def show_lobby_again(self, event=None):
        if self.socket is not None:
            self.socket.close()
            self.socket = None
        self.table_state = None
        self.show_lobby(self.nickname)
    
    def on_close(self):
        if self.socket is not None:
            self.socket.close()
            self.socket = None
        self.destroy()
        
    def send_to_server(self, data):
        if self.socket is None or self.socket.ws is None:
            self.set_status("Нет соединения с сервером")
            return
        self.socket.send(data)
    
    def show_error(self, text):
        self.canvas.itemconfig(self.error_item, text=text)

    def on_enter(self, event):
        if self.screen == "login":
            self.do_login()
        elif self.screen == "register":
            self.do_register()
        elif self.screen == "profile":
            self.save_profile()