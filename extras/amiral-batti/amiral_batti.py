import tkinter as tk
from tkinter import messagebox
import random
import socket
import threading
import os

from protokol import MesajOkuyucu, paketle

try:
    from PIL import Image, ImageTk
    HAS_PIL = True
except ImportError:
    HAS_PIL = False

BOARD_SIZE = 10
SHIPS = {
    "Uçak Gemisi": 5,
    "Kruvazör": 4,
    "Denizaltı": 3,
    "Fırkateyn": 3,
    "Mayın Gemisi": 2
}
EMOJIS = {
    "Uçak Gemisi": "🚢",
    "Kruvazör": "🛳",
    "Denizaltı": "⛴",
    "Fırkateyn": "🚤",
    "Mayın Gemisi": "⛵"
}

class BattleshipGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Amiral Battı v1.0")
        self.root.geometry("1280x900")
        self.root.resizable(False, False)
        self.total_ship_cells = sum(SHIPS.values())
        self.conn = None
        self.server = None
        
        self.empty_image = tk.PhotoImage()
        self.base_images = {}
        self.cropped_ship_cache = {}
        if HAS_PIL:
            try:
                klasor = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets")
                self.base_images["🚢"] = Image.open(os.path.join(klasor, "carrier.png"))
                self.base_images["🛳"] = Image.open(os.path.join(klasor, "cruiser.png"))
                self.base_images["⛴"] = Image.open(os.path.join(klasor, "submarine.png"))
                self.base_images["🚤"] = Image.open(os.path.join(klasor, "frigate.png"))
                self.base_images["⛵"] = Image.open(os.path.join(klasor, "mine.png"))
            except Exception as e:
                print("Gemi görselleri yüklenemedi:", e)

        self.main_menu()

    def clear_window(self):
        for widget in self.root.winfo_children():
            widget.destroy()

    def close_connections(self):
        self.lan_game_over = True
        self._deneme = None
        if self.conn:
            try:
                self.conn.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            self.conn.close()
            self.conn = None
        if self.server:
            self.server.close()
            self.server = None

    def main_menu(self):
        self.close_connections()
        self.clear_window()
        self.root.configure(bg="#1a252f")  # Koyu lacivert (okyanus) arka plan
        
        title_frame = tk.Frame(self.root, bg="#1a252f")
        title_frame.pack(pady=(120, 60))
        
        tk.Label(title_frame, text="AMİRAL BATTI", font=("Helvetica", 54, "bold"), bg="#1a252f", fg="#f1c40f").pack()
        tk.Label(title_frame, text="Savaş Pozisyonu Alın!", font=("Helvetica", 16, "italic"), bg="#1a252f", fg="#bdc3c7").pack(pady=(10, 0))
        
        btn_font = ("Helvetica", 14, "bold")
        
        tk.Button(self.root, text="Bilgisayara Karşı Oyna", font=btn_font, width=30, height=2, 
                  bg="#2ecc71", fg="white", activebackground="#27ae60", activeforeground="white", 
                  relief="flat", cursor="hand2", command=self.init_pve).pack(pady=12)
                  
        tk.Button(self.root, text="2 Kişilik (Aynı Bilgisayarda)", font=btn_font, width=30, height=2, 
                  bg="#3498db", fg="white", activebackground="#2980b9", activeforeground="white", 
                  relief="flat", cursor="hand2", command=self.init_pvp).pack(pady=12)
                  
        tk.Button(self.root, text="Ağ Üzerinden Oyna (LAN)", font=btn_font, width=30, height=2, 
                  bg="#e67e22", fg="white", activebackground="#d35400", activeforeground="white", 
                  relief="flat", cursor="hand2", command=self.lan_menu).pack(pady=12)
                  
        tk.Button(self.root, text="Çıkış", font=("Helvetica", 12, "bold"), width=15, height=2, 
                  bg="#e74c3c", fg="white", activebackground="#c0392b", activeforeground="white", 
                  relief="flat", cursor="hand2", command=self.root.quit).pack(pady=(40, 10))

    def create_empty_board(self):
        return [["~" for _ in range(BOARD_SIZE)] for _ in range(BOARD_SIZE)]

    def place_ships_randomly(self, board):
        for ship_name, ship_size in SHIPS.items():
            emoji = EMOJIS[ship_name]
            placed = False
            while not placed:
                orientation = random.choice(["H", "V"])
                if orientation == "H":
                    row = random.randint(0, BOARD_SIZE - 1)
                    col = random.randint(0, BOARD_SIZE - ship_size)
                    if all(board[row][c] == "~" for c in range(col, col + ship_size)):
                        for c in range(col, col + ship_size): board[row][c] = emoji
                        placed = True
                else:
                    row = random.randint(0, BOARD_SIZE - ship_size)
                    col = random.randint(0, BOARD_SIZE - 1)
                    if all(board[r][col] == "~" for r in range(row, row + ship_size)):
                        for r in range(row, row + ship_size): board[r][col] = emoji
                        placed = True

    def get_coord_str(self, r, c):
        return f"{chr(65+r)}{c+1}"

    def add_log(self, msg):
        if not hasattr(self, 'game_logs'):
            self.game_logs = []
        self.game_logs.append(msg)
        if hasattr(self, 'log_listbox') and self.log_listbox.winfo_exists():
            self.log_listbox.insert(tk.END, msg)
            self.log_listbox.yview(tk.END)

    def draw_grid_with_headers(self, parent_frame, buttons_array, cursor="arrow", click_handler=None):
        tk.Label(parent_frame, text="", width=3, bg="#f0f0f0").grid(row=0, column=0)
        for c in range(BOARD_SIZE):
            tk.Label(parent_frame, text=str(c+1), font=("Helvetica", 10, "bold"), bg="#f0f0f0").grid(row=0, column=c+1)
            
        for r in range(BOARD_SIZE):
            tk.Label(parent_frame, text=chr(65+r), font=("Helvetica", 10, "bold"), bg="#f0f0f0").grid(row=r+1, column=0, padx=2)
            for c in range(BOARD_SIZE):
                if click_handler:
                    btn = tk.Button(parent_frame, cursor=cursor, command=lambda r=r, c=c: click_handler(r, c))
                else:
                    btn = tk.Button(parent_frame, cursor=cursor)
                btn.grid(row=r+1, column=c+1, padx=0, pady=0)
                buttons_array[r][c] = btn

    def _get_raw_emoji(self, val):
        if val.startswith("R_") or val.startswith("X_"): return val[2:]
        return val

    def get_ship_context(self, board, r, c, cell_val):
        raw_emoji = self._get_raw_emoji(cell_val)
        col_min = c
        while col_min > 0 and self._get_raw_emoji(board[r][col_min-1]) == raw_emoji: col_min -= 1
        col_max = c
        while col_max < BOARD_SIZE-1 and self._get_raw_emoji(board[r][col_max+1]) == raw_emoji: col_max += 1
        length_h = col_max - col_min + 1
        
        row_min = r
        while row_min > 0 and self._get_raw_emoji(board[row_min-1][c]) == raw_emoji: row_min -= 1
        row_max = r
        while row_max < BOARD_SIZE-1 and self._get_raw_emoji(board[row_max+1][c]) == raw_emoji: row_max += 1
        length_v = row_max - row_min + 1
        
        if length_h > 1: return "H", c - col_min, length_h
        elif length_v > 1: return "V", r - row_min, length_v
        else: return "H", 0, 1

    def get_ship_part(self, emoji, orientation, index, length):
        cache_key = (emoji, orientation, index, length)
        if cache_key in self.cropped_ship_cache: return self.cropped_ship_cache[cache_key]
        if emoji not in self.base_images: return None
        
        base = self.base_images[emoji]
        is_base_horizontal = base.width > base.height
        
        if orientation == "H":
            target_size = (35 * length, 35)
            img = base.copy()
            if not is_base_horizontal: img = img.rotate(-90, expand=True)
            img = img.resize(target_size, Image.Resampling.LANCZOS)
            cropped = img.crop((index * 35, 0, (index + 1) * 35, 35))
        else:
            target_size = (35, 35 * length)
            img = base.copy()
            if is_base_horizontal: img = img.rotate(90, expand=True)
            img = img.resize(target_size, Image.Resampling.LANCZOS)
            cropped = img.crop((0, index * 35, 35, (index + 1) * 35))
            
        photo = ImageTk.PhotoImage(cropped)
        self.cropped_ship_cache[cache_key] = photo
        return photo

    def setup_game_layout(self):
        self.clear_window()
        self.root.configure(bg="#f0f0f0")
        
        main_frame = tk.Frame(self.root, bg="#f0f0f0")
        main_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.left_col = tk.Frame(main_frame, bg="#f0f0f0")
        self.left_col.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.boards_frame = tk.Frame(self.left_col, bg="#f0f0f0")
        self.boards_frame.pack(fill=tk.X, pady=5)
        
        self.lf_my = tk.LabelFrame(self.boards_frame, text="Gemileriniz:", font=("Helvetica", 10), bg="#f0f0f0", padx=10, pady=10)
        self.lf_my.pack(side=tk.LEFT, padx=10)
        self.m_buttons = [[None]*BOARD_SIZE for _ in range(BOARD_SIZE)]
        
        self.lf_enemy = tk.LabelFrame(self.boards_frame, text="Rakibiniz:", font=("Helvetica", 10), bg="#f0f0f0", padx=10, pady=10)
        self.lf_enemy.pack(side=tk.LEFT, padx=10)
        self.e_buttons = [[None]*BOARD_SIZE for _ in range(BOARD_SIZE)]
        
        lf_log = tk.LabelFrame(self.left_col, text="Oyun günlüğü:", font=("Helvetica", 10), bg="#f0f0f0", padx=5, pady=5)
        lf_log.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        scrollbar = tk.Scrollbar(lf_log)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.log_listbox = tk.Listbox(lf_log, yscrollcommand=scrollbar.set, font=("Consolas", 10), bg="white")
        self.log_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.log_listbox.yview)
        
        self.right_col = tk.Frame(main_frame, bg="#f0f0f0", width=350)
        self.right_col.pack(side=tk.RIGHT, fill=tk.Y, padx=10)
        self.right_col.pack_propagate(False)

    # ---------- OYUN MANTIĞI ----------
    def process_shoot(self, board, r, c):
        cell = board[r][c]
        if cell in ["O", "R_~"] or cell.startswith("X_"):
            return False, True
            
        actual_cell = cell[2:] if cell.startswith("R_") else cell
        if actual_cell == "~":
            board[r][c] = "O"
            return False, False
        else:
            board[r][c] = "X_" + actual_cell
            return True, False

    def process_radar(self, board, r, c):
        for i in range(4):
            for j in range(4):
                nr, nc = r+i, c+j
                if 0<=nr<BOARD_SIZE and 0<=nc<BOARD_SIZE:
                    cell = board[nr][nc]
                    if cell == "~":
                        board[nr][nc] = "R_~"
                    elif cell not in ["O", "R_~"] and not cell.startswith("X_") and not cell.startswith("R_"):
                        board[nr][nc] = "R_" + cell

    def process_torpedo(self, board, r, c):
        new_hits = 0
        for i in range(-1, 2):
            for j in range(-1, 2):
                nr, nc = r+i, c+j
                if 0<=nr<BOARD_SIZE and 0<=nc<BOARD_SIZE:
                    is_hit, already = self.process_shoot(board, nr, nc)
                    if is_hit and not already:
                        new_hits += 1
        return new_hits

    def update_btn(self, btn, board, r, c, is_enemy):
        cell = board[r][c]
        img_to_use = self.empty_image
        raw = self._get_raw_emoji(cell)
        is_ship = raw in EMOJIS.values()
        
        if is_ship and HAS_PIL:
            orientation, idx, length = self.get_ship_context(board, r, c, cell)
            part = self.get_ship_part(raw, orientation, idx, length)
            if part: img_to_use = part
            
        if cell == "~":
            bg, txt, state = "dodgerblue", "", "normal" if is_enemy else "disabled"
        elif cell == "O":
            bg, txt, state = "lightgray", "O", "disabled"
            img_to_use = self.empty_image
        elif cell == "R_~":
            bg, txt, state = "#7f8c8d", "", "disabled"
            img_to_use = self.empty_image
        elif cell.startswith("X_"):
            bg, txt, state = "red", "X", "disabled"
        elif cell.startswith("R_"):
            bg, txt, state = "orange", "", "normal" if is_enemy else "disabled"
        else:
            if is_enemy:
                bg, txt, state = "dodgerblue", "", "normal"
                img_to_use = self.empty_image
            else:
                bg, txt, state = "dodgerblue", "", "disabled"
                
        if not is_enemy: state = "disabled"
        
        if is_ship and (not is_enemy or cell.startswith("R_") or cell.startswith("X_")):
            fg_col = "#e74c3c" if txt == "X" else "white"
            btn.config(bg=bg, text=txt, image=img_to_use, compound="center", width=35, height=35, state=state, fg=fg_col, disabledforeground=fg_col, font=("Helvetica", 20, "bold"))
        else:
            btn.config(bg=bg, text=txt, image=img_to_use, compound="center", width=35, height=35, state=state, fg="black", disabledforeground="black", font=("Helvetica", 10))

    def redraw_boards(self, my_board, m_btns, enemy_board, e_btns):
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                self.update_btn(m_btns[r][c], my_board, r, c, is_enemy=False)
                self.update_btn(e_btns[r][c], enemy_board, r, c, is_enemy=True)

    def draw_abilities_ui(self, parent, radars, torpedos):
        lf_tools = tk.LabelFrame(parent, text="Özel Yetenekler:", font=("Helvetica", 10), bg="#f0f0f0", padx=10, pady=10)
        lf_tools.pack(fill=tk.X, pady=5)
        
        self.ability_var = tk.StringVar(value="Normal")
        self.rad_normal = tk.Radiobutton(lf_tools, text="Normal Atış", variable=self.ability_var, value="Normal", bg="#f0f0f0")
        self.rad_normal.pack(anchor="w", pady=2)
        self.rad_radar = tk.Radiobutton(lf_tools, text=f"Radar (4x4) [{radars}]", variable=self.ability_var, value="Radar", bg="#f0f0f0", state="normal" if radars>0 else "disabled")
        self.rad_radar.pack(anchor="w", pady=2)
        self.rad_torpedo = tk.Radiobutton(lf_tools, text=f"Torpido (3x3) [{torpedos}]", variable=self.ability_var, value="Torpedo", bg="#f0f0f0", state="normal" if torpedos>0 else "disabled")
        self.rad_torpedo.pack(anchor="w", pady=2)

    def update_abilities_ui(self, radars, torpedos):
        self.rad_radar.config(text=f"Radar (4x4) [{radars}]", state="normal" if radars > 0 else "disabled")
        self.rad_torpedo.config(text=f"Torpido (3x3) [{torpedos}]", state="normal" if torpedos > 0 else "disabled")
        if self.ability_var.get() == "Radar" and radars == 0: self.ability_var.set("Normal")
        if self.ability_var.get() == "Torpedo" and torpedos == 0: self.ability_var.set("Normal")

    def build_chat_ui(self, parent):
        self.lf_chat = tk.LabelFrame(parent, text="Sohbet:", font=("Helvetica", 10, "bold"), bg="#f0f0f0", padx=5, pady=5)
        self.lf_chat.pack(fill=tk.BOTH, expand=True, pady=10)
        
        self.chat_display = tk.Text(self.lf_chat, height=6, font=("Helvetica", 10), state="disabled", bg="white", wrap="word")
        self.chat_display.pack(fill=tk.BOTH, expand=True, pady=2)
        self.chat_display.tag_config("me", foreground="#2980b9", font=("Helvetica", 10, "bold"))
        self.chat_display.tag_config("enemy", foreground="#c0392b", font=("Helvetica", 10, "bold"))
        self.chat_display.tag_config("normal", foreground="black")
        
        for text, tag in getattr(self, 'chat_history', []):
            self.chat_display.config(state="normal")
            self.chat_display.insert(tk.END, text, tag)
        self.chat_display.config(state="disabled")
        self.chat_display.see(tk.END)
        
        chat_bottom = tk.Frame(self.lf_chat, bg="#f0f0f0")
        chat_bottom.pack(fill=tk.X, pady=(5, 0))
        
        self.chat_entry = tk.Entry(chat_bottom, font=("Helvetica", 10))
        self.chat_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.chat_entry.bind("<Return>", lambda e: self.send_chat())
        
        tk.Button(chat_bottom, text="Gönder", command=self.send_chat, bg="#3498db", fg="white", relief="flat", font=("Helvetica", 9, "bold")).pack(side=tk.RIGHT)

    def send_chat(self):
        if not getattr(self, 'conn', None): return
        msg = self.chat_entry.get().strip()
        if not msg: return
        self.chat_entry.delete(0, tk.END)
        try:
            self._gonder(f"CHAT {msg}")
            self.display_chat("Sen: ", "me")
            self.display_chat(msg + "\n", "normal")
        except:
            self.add_log("Mesaj gönderilemedi!")

    def display_chat(self, text, tag, save=True):
        if save:
            if not hasattr(self, 'chat_history'): self.chat_history = []
            self.chat_history.append((text, tag))
        if not hasattr(self, 'chat_display') or not self.chat_display.winfo_exists(): return
        self.chat_display.config(state="normal")
        self.chat_display.insert(tk.END, text, tag)
        self.chat_display.see(tk.END)
        self.chat_display.config(state="disabled")

    # ---------- YERLEŞTİRME AŞAMASI ----------
    def start_placement(self, target_board, callback, title_text="Gemilerinizi Yerleştirin"):
        self.setup_game_layout()
        self.placement_board = target_board
        self.placement_callback = callback
        self.ships_to_place = list(SHIPS.items())
        self.current_ship_idx = 0
        self.orientation = "H"
        
        self.p_buttons = self.m_buttons
        self.draw_grid_with_headers(self.lf_my, self.p_buttons, cursor="crosshair", click_handler=self.place_ship_at)
        self.draw_grid_with_headers(self.lf_enemy, self.e_buttons, cursor="arrow")
        
        lf_alloc = tk.LabelFrame(self.right_col, text="Gemi yerleşimi:", font=("Helvetica", 12, "bold"), bg="#f0f0f0", padx=15, pady=15)
        lf_alloc.pack(fill=tk.X, pady=10)
        
        self.lbl_current_ship = tk.Label(lf_alloc, text="", font=("Helvetica", 12, "bold"), bg="#f0f0f0", fg="blue")
        self.lbl_current_ship.pack(pady=10)
        
        self.btn_rotate = tk.Button(lf_alloc, text="Yön: YATAY (Değiştir)", command=self.toggle_orientation, font=("Helvetica", 11), height=2)
        self.btn_rotate.pack(fill=tk.X, pady=10)
        
        btn_frame = tk.Frame(lf_alloc, bg="#f0f0f0")
        btn_frame.pack(fill=tk.X, pady=10)
        tk.Button(btn_frame, text="Sıfırla", command=self.reset_placement, font=("Helvetica", 10), height=2).pack(side=tk.LEFT, expand=True, fill=tk.X, padx=2)
        tk.Button(btn_frame, text="Rastgele", command=self.do_random_placement, font=("Helvetica", 10), height=2).pack(side=tk.RIGHT, expand=True, fill=tk.X, padx=2)
        
        self.btn_confirm = tk.Button(lf_alloc, text="Onayla ve Başla", command=self.placement_callback, state="disabled", font=("Helvetica", 12, "bold"), height=2)
        self.btn_confirm.pack(fill=tk.X, pady=20)
        
        if getattr(self, 'conn', None):
            self.build_chat_ui(self.right_col)
        
        self.add_log(f"--- YERLEŞTİRME AŞAMASI: {title_text} ---")
        self.update_placement_ui()

    def toggle_orientation(self):
        self.orientation = "V" if self.orientation == "H" else "H"
        self.btn_rotate.config(text=f"Yön: {'YATAY' if self.orientation == 'H' else 'DİKEY'} (Değiştir)")

    def reset_placement(self):
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE): self.placement_board[r][c] = "~"
        self.current_ship_idx = 0
        self.update_placement_ui()

    def do_random_placement(self):
        self.reset_placement()
        self.place_ships_randomly(self.placement_board)
        self.current_ship_idx = len(self.ships_to_place)
        self.update_placement_ui()

    def place_ship_at(self, r, c):
        if self.current_ship_idx >= len(self.ships_to_place): return
        ship_name, ship_size = self.ships_to_place[self.current_ship_idx]
        can_place = True
        if self.orientation == "H":
            if c + ship_size > BOARD_SIZE: can_place = False
            else:
                for i in range(ship_size):
                    if self.placement_board[r][c+i] != "~": can_place = False
        else:
            if r + ship_size > BOARD_SIZE: can_place = False
            else:
                for i in range(ship_size):
                    if self.placement_board[r+i][c] != "~": can_place = False
                    
        if can_place:
            emoji = EMOJIS[ship_name]
            if self.orientation == "H":
                for i in range(ship_size): self.placement_board[r][c+i] = emoji
            else:
                for i in range(ship_size): self.placement_board[r+i][c] = emoji
            self.current_ship_idx += 1
            self.update_placement_ui()

    def update_placement_ui(self):
        for r in range(BOARD_SIZE):
            for c in range(BOARD_SIZE):
                cell = self.placement_board[r][c]
                if cell == "~": 
                    self.p_buttons[r][c].config(bg="dodgerblue", text="", image=self.empty_image, width=35, height=35)
                else: 
                    raw = self._get_raw_emoji(cell)
                    if raw in EMOJIS.values() and HAS_PIL:
                        orientation, idx, length = self.get_ship_context(self.placement_board, r, c, cell)
                        part = self.get_ship_part(raw, orientation, idx, length)
                        self.p_buttons[r][c].config(bg="dodgerblue", text="", image=part if part else self.empty_image, width=35, height=35, disabledforeground="white")
                    else:
                        self.p_buttons[r][c].config(bg="dodgerblue", text=cell, image=self.empty_image, compound="center", width=35, height=35, disabledforeground="black")
                
                self.e_buttons[r][c].config(bg="dodgerblue", text="", image=self.empty_image, width=35, height=35, state="disabled")
                
        if self.current_ship_idx < len(self.ships_to_place):
            ship_name, ship_size = self.ships_to_place[self.current_ship_idx]
            self.lbl_current_ship.config(text=f"Sıradaki: {ship_name} ({ship_size} Kare)")
            self.btn_confirm.config(state="disabled")
        else:
            self.lbl_current_ship.config(text="Tüm gemiler yerleştirildi!")
            self.btn_confirm.config(state="normal")

    # ---------- PVE ----------
    def init_pve(self):
        self.game_logs = []
        self.player_board = self.create_empty_board()
        self.ai_board = self.create_empty_board()
        self.place_ships_randomly(self.ai_board)
        self.start_placement(self.player_board, callback=self.start_pve, title_text="Senin Sıran (PVE)")

    def start_pve(self):
        self.player_hits = 0
        self.ai_hits = 0
        self.radars, self.torpedos = 3, 2
        self.player_turn = True
        self.game_over = False
        self.add_log("Oyun Başladı! Sıra sizde.")
        self.draw_pve_ui()

    def draw_pve_ui(self):
        self.setup_game_layout()
        self.draw_grid_with_headers(self.lf_my, self.m_buttons, cursor="arrow")
        self.draw_grid_with_headers(self.lf_enemy, self.e_buttons, cursor="crosshair", click_handler=self.pve_player_shoot)
        
        for log in self.game_logs: self.log_listbox.insert(tk.END, log)
        self.log_listbox.yview(tk.END)
        
        lf_info = tk.LabelFrame(self.right_col, text="Oyun Durumu:", font=("Helvetica", 10), bg="#f0f0f0", padx=10, pady=10)
        lf_info.pack(fill=tk.X, pady=5)
        self.pve_info = tk.Label(lf_info, text="Sizin Sıranız", font=("Helvetica", 11, "bold"), bg="#f0f0f0", fg="green")
        self.pve_info.pack(pady=5)
        
        self.draw_abilities_ui(self.right_col, self.radars, self.torpedos)
        tk.Button(self.right_col, text="Ana Menüye Dön", command=self.main_menu).pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        
        self.redraw_boards(self.player_board, self.m_buttons, self.ai_board, self.e_buttons)

    def pve_player_shoot(self, r, c):
        if not self.player_turn or self.game_over: return
        sel = self.ability_var.get()
        coord = self.get_coord_str(r, c)
        
        if sel == "Normal":
            is_hit, already = self.process_shoot(self.ai_board, r, c)
            if already: return
            if is_hit:
                self.player_hits += 1
                self.add_log(f"Sen -> {coord}: İSABET! (Normal)")
                self.pve_info.config(text="İSABET! Tekrar atış yap.", fg="green")
            else:
                self.add_log(f"Sen -> {coord}: KARAVANA! (Normal)")
                self.pve_info.config(text="KARAVANA! Bilgisayar hamle yapıyor...", fg="red")
                self.player_turn = False
                self.root.after(1000, self.pve_ai_shoot)
                
        elif sel == "Radar":
            if self.radars <= 0: return
            self.radars -= 1
            self.process_radar(self.ai_board, r, c)
            self.update_abilities_ui(self.radars, self.torpedos)
            self.add_log(f"Sen -> {coord}: RADAR KULLANILDI (4x4)")
            self.pve_info.config(text="Radar kullanıldı! Sıra bilgisayarda.", fg="blue")
            self.player_turn = False
            self.root.after(2000, self.pve_ai_shoot)
            
        elif sel == "Torpedo":
            if self.torpedos <= 0: return
            self.torpedos -= 1
            new_hits = self.process_torpedo(self.ai_board, r, c)
            self.player_hits += new_hits
            self.update_abilities_ui(self.radars, self.torpedos)
            self.add_log(f"Sen -> {coord}: TORPİDO FIRLATILDI (3x3)")
            self.pve_info.config(text="Torpido kullanıldı! Sıra bilgisayarda.", fg="blue")
            self.player_turn = False
            self.root.after(2000, self.pve_ai_shoot)
            
        self.redraw_boards(self.player_board, self.m_buttons, self.ai_board, self.e_buttons)
        if self.player_hits >= self.total_ship_cells:
            self.game_over = True
            messagebox.showinfo("Oyun Bitti", "Tebrikler Kazandınız! Tüm düşman gemilerini batırdınız.")
            self.main_menu()

    def pve_ai_shoot(self):
        if self.game_over: return
        target = None
        while not target:
            r, c = random.randint(0, BOARD_SIZE-1), random.randint(0, BOARD_SIZE-1)
            cell = self.player_board[r][c]
            if cell not in ["O", "R_~"] and not cell.startswith("X_"):
                target = (r, c)
        
        is_hit, already = self.process_shoot(self.player_board, target[0], target[1])
        self.redraw_boards(self.player_board, self.m_buttons, self.ai_board, self.e_buttons)
        coord = self.get_coord_str(target[0], target[1])
        
        if is_hit:
            self.ai_hits += 1
            self.add_log(f"Bilgisayar -> {coord}: İSABET!")
            if self.ai_hits >= self.total_ship_cells:
                self.game_over = True
                messagebox.showinfo("Oyun Bitti", "Kaybettiniz! Bilgisayar tüm gemilerinizi batırdı.")
                self.main_menu()
                return
            self.pve_info.config(text="Bilgisayar geminizi vurdu! Tekrar atış yapıyor.", fg="red")
            self.root.after(1000, self.pve_ai_shoot)
        else:
            self.add_log(f"Bilgisayar -> {coord}: ISKALADI!")
            self.pve_info.config(text="Bilgisayar ıskaladı. Sıra sizde!", fg="green")
            self.player_turn = True

    # ---------- PVP (Yerel) ----------
    def init_pvp(self):
        self.game_logs = []
        self.p1_board = self.create_empty_board()
        self.p2_board = self.create_empty_board()
        self.start_placement(self.p1_board, callback=self.after_p1_placement, title_text="1. Oyuncu: Gemilerinizi Diziniz")

    def after_p1_placement(self):
        self.clear_window()
        self.root.configure(bg="#f0f0f0")
        tk.Label(self.root, text="Sıra: 2. Oyuncu", font=("Helvetica", 24, "bold"), bg="#f0f0f0", fg="#2c3e50").pack(pady=80)
        tk.Label(self.root, text="Lütfen 1. Oyuncu ekrana bakmasın!", font=("Helvetica", 14), bg="#f0f0f0", fg="#e74c3c").pack(pady=10)
        tk.Button(self.root, text="Devam Etmek İçin Tıklayın", font=("Helvetica", 14), 
                  command=lambda: self.start_placement(self.p2_board, callback=self.start_pvp, title_text="2. Oyuncu: Gemilerinizi Diziniz")).pack(pady=30)

    def start_pvp(self):
        self.p1_hits, self.p2_hits = 0, 0
        self.p1_radars, self.p1_torpedos = 3, 2
        self.p2_radars, self.p2_torpedos = 3, 2
        self.current_player = 1
        self.game_over = False
        self.add_log("Oyun Başladı! İlk atış 1. Oyuncunun.")
        self.show_pass_screen()

    def show_pass_screen(self):
        self.clear_window()
        self.root.configure(bg="#f0f0f0")
        player_name = "1. Oyuncu" if self.current_player == 1 else "2. Oyuncu"
        tk.Label(self.root, text=f"Sıra: {player_name}", font=("Helvetica", 24, "bold"), bg="#f0f0f0", fg="#2c3e50").pack(pady=80)
        tk.Label(self.root, text="Lütfen diğer oyuncu ekrana bakmasın!", font=("Helvetica", 14), bg="#f0f0f0", fg="#e74c3c").pack(pady=10)
        tk.Button(self.root, text="Savaşa Başla!", font=("Helvetica", 14), command=self.draw_pvp_ui).pack(pady=30)

    def draw_pvp_ui(self):
        if self.game_over: return
        self.setup_game_layout()
        player_name = "1. Oyuncu" if self.current_player == 1 else "2. Oyuncu"
        my_board = self.p1_board if self.current_player == 1 else self.p2_board
        enemy_board = self.p2_board if self.current_player == 1 else self.p1_board
        
        self.draw_grid_with_headers(self.lf_my, self.m_buttons, cursor="arrow")
        self.draw_grid_with_headers(self.lf_enemy, self.e_buttons, cursor="crosshair", click_handler=self.pvp_shoot)
        
        for log in self.game_logs: self.log_listbox.insert(tk.END, log)
        self.log_listbox.yview(tk.END)
        
        lf_info = tk.LabelFrame(self.right_col, text="Oyun Durumu:", font=("Helvetica", 10), bg="#f0f0f0", padx=10, pady=10)
        lf_info.pack(fill=tk.X, pady=5)
        self.pvp_info = tk.Label(lf_info, text=f"{player_name} Sırası", font=("Helvetica", 11, "bold"), bg="#f0f0f0", fg="green")
        self.pvp_info.pack(pady=5)
        
        radars = self.p1_radars if self.current_player == 1 else self.p2_radars
        torpedos = self.p1_torpedos if self.current_player == 1 else self.p2_torpedos
        self.draw_abilities_ui(self.right_col, radars, torpedos)
        tk.Button(self.right_col, text="Ana Menü", command=self.main_menu).pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        
        self.redraw_boards(my_board, self.m_buttons, enemy_board, self.e_buttons)

    def pvp_shoot(self, r, c):
        if self.game_over: return
        my_board = self.p1_board if self.current_player == 1 else self.p2_board
        enemy_board = self.p2_board if self.current_player == 1 else self.p1_board
        sel = self.ability_var.get()
        player_name = "1. Oyuncu" if self.current_player == 1 else "2. Oyuncu"
        coord = self.get_coord_str(r, c)
        
        def check_pvp_win():
            if self.current_player == 1 and self.p1_hits >= self.total_ship_cells:
                self.game_over = True
                messagebox.showinfo("Oyun Bitti", "Tebrikler! 1. Oyuncu Kazandı!")
                self.main_menu()
                return True
            if self.current_player == 2 and self.p2_hits >= self.total_ship_cells:
                self.game_over = True
                messagebox.showinfo("Oyun Bitti", "Tebrikler! 2. Oyuncu Kazandı!")
                self.main_menu()
                return True
            return False

        if sel == "Normal":
            is_hit, already = self.process_shoot(enemy_board, r, c)
            if already: return
            if is_hit:
                if self.current_player == 1: self.p1_hits += 1
                else: self.p2_hits += 1
                self.add_log(f"{player_name} -> {coord}: İSABET! (Normal)")
                self.redraw_boards(my_board, self.m_buttons, enemy_board, self.e_buttons)
                if check_pvp_win(): return
                self.pvp_info.config(text="İSABET! Tekrar atış yapın.", fg="green")
            else:
                self.add_log(f"{player_name} -> {coord}: KARAVANA! (Normal)")
                self.redraw_boards(my_board, self.m_buttons, enemy_board, self.e_buttons)
                self.pvp_info.config(text="KARAVANA! Sıra geçiyor...", fg="red")
                self.current_player = 2 if self.current_player == 1 else 1
                self.root.after(1500, self.show_pass_screen)

        elif sel == "Radar":
            rads = self.p1_radars if self.current_player == 1 else self.p2_radars
            if rads <= 0: return
            if self.current_player == 1: self.p1_radars -= 1
            else: self.p2_radars -= 1
            
            self.process_radar(enemy_board, r, c)
            self.add_log(f"{player_name} -> {coord}: RADAR KULLANDI")
            self.redraw_boards(my_board, self.m_buttons, enemy_board, self.e_buttons)
            self.pvp_info.config(text="Radar Kullanıldı! Sıra geçiyor...", fg="blue")
            self.current_player = 2 if self.current_player == 1 else 1
            self.root.after(2000, self.show_pass_screen)

        elif sel == "Torpedo":
            torps = self.p1_torpedos if self.current_player == 1 else self.p2_torpedos
            if torps <= 0: return
            if self.current_player == 1: self.p1_torpedos -= 1
            else: self.p2_torpedos -= 1
            
            new_hits = self.process_torpedo(enemy_board, r, c)
            if self.current_player == 1: self.p1_hits += new_hits
            else: self.p2_hits += new_hits
            
            self.add_log(f"{player_name} -> {coord}: TORPİDO FIRLATTI")
            self.redraw_boards(my_board, self.m_buttons, enemy_board, self.e_buttons)
            if check_pvp_win(): return
            
            self.pvp_info.config(text="Torpido Kullanıldı! Sıra geçiyor...", fg="blue")
            self.current_player = 2 if self.current_player == 1 else 1
            self.root.after(2000, self.show_pass_screen)

    # ---------- LAN ----------
    def lan_menu(self):
        self.setup_game_layout()
        self.draw_grid_with_headers(self.lf_my, self.m_buttons, cursor="arrow")
        self.draw_grid_with_headers(self.lf_enemy, self.e_buttons, cursor="arrow")
        
        lf_conn = tk.LabelFrame(self.right_col, text="Bağlantı ayarları:", font=("Helvetica", 10), bg="#f0f0f0", padx=10, pady=10)
        lf_conn.pack(fill=tk.X, pady=5)
        
        tk.Label(lf_conn, text=f"Benim IP adresim: {self.get_local_ip()}", bg="#f0f0f0").pack(anchor="w")
        tk.Label(lf_conn, text="Port:", bg="#f0f0f0").pack(anchor="w")
        self.port_entry = tk.Entry(lf_conn)
        self.port_entry.insert(0, "5555")
        self.port_entry.pack(fill=tk.X, pady=2)
        tk.Button(lf_conn, text="Oda Kur", command=self.host_game).pack(fill=tk.X, pady=5)
        
        tk.Label(lf_conn, text="Katılmak için IP:", bg="#f0f0f0").pack(anchor="w", pady=(10,0))
        self.ip_entry = tk.Entry(lf_conn)
        self.ip_entry.pack(fill=tk.X, pady=2)
        tk.Button(lf_conn, text="Odaya Katıl", command=self.join_game).pack(fill=tk.X, pady=5)
        
        tk.Button(self.right_col, text="Ana Menü", command=self.main_menu).pack(side=tk.BOTTOM, fill=tk.X, pady=10)

    def get_local_ip(self):
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            ip = s.getsockname()[0]
            s.close()
            return ip
        except: return "127.0.0.1"

    def _port_al(self):
        metin = self.port_entry.get().strip()
        if metin.isdecimal() and len(metin) <= 5 and 1024 <= int(metin) <= 65535:
            return int(metin)
        messagebox.showerror("Hatalı port", "Port 1024 ile 65535 arasında bir tam sayı olmalıdır.")
        return None

    def host_game(self):
        if self._deneme is not None:
            return
        port = self._port_al()
        if port is None:
            return
        try:
            self.server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        except OSError as hata:
            messagebox.showerror("Hata", f"Sunucu oluşturulamadı. Hata kodu: {hata.errno}")
            return
        self._deneme = self.server
        threading.Thread(target=self.host_server_thread, args=(self.server, port), daemon=True).start()

    def host_server_thread(self, server, port):
        try:
            server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            server.bind(("0.0.0.0", port))
            server.listen(1)
            self.root.after(0, self._oda_hazir, server, port)
            conn, _ = server.accept()
        except OSError as hata:
            self.root.after(0, self._baglanti_hatasi, server,
                            f"Sunucu {port} portunda açılamadı. Hata kodu: {hata.errno}")
            return
        self.root.after(0, self._baglandi, server, conn, True)

    def _oda_hazir(self, server, port):
        if self._deneme is server:
            self.add_log(f"Oda kuruldu. Port: {port}. Katılımcı bekleniyor...")

    def join_game(self):
        if self._deneme is not None:
            return
        port = self._port_al()
        if port is None:
            return
        ip = self.ip_entry.get().strip()
        self._deneme = object()
        threading.Thread(target=self.join_server_thread, args=(self._deneme, ip, port), daemon=True).start()

    def join_server_thread(self, deneme, ip, port):
        try:
            conn = socket.create_connection((ip, port), timeout=5)
            conn.settimeout(None)
        except (OSError, ValueError):
            self.root.after(0, self._baglanti_hatasi, deneme,
                            "Bağlantı kurulamadı. IP adresini ve portu kontrol edin.")
            return
        self.root.after(0, self._baglandi, deneme, conn, False)

    def _baglanti_hatasi(self, deneme, mesaj):
        if self._deneme is deneme:
            self.close_connections()
            messagebox.showerror("Bağlantı hatası", mesaj)

    def _baglandi(self, deneme, conn, is_host):
        # Menüye dönüldükten sonra tamamlanan bağlantıları kullanma.
        if self._deneme is not deneme:
            conn.close()
            return
        if self.server:
            self.server.close()
            self.server = None
        self.conn = conn
        self.init_lan_game(is_host=is_host)

    def init_lan_game(self, is_host):
        self.game_logs = []
        self.chat_history = []
        self.is_host = is_host
        self.my_turn = is_host
        self.lan_game_over = False
        self.radars = 3
        self.torpedos = 2
        self.enemy_ready = False
        self.my_placement_done = False
        self.my_board = self.create_empty_board()
        self.enemy_board = self.create_empty_board()
        self.my_hits_taken = 0
        
        threading.Thread(target=self.lan_receive_thread, args=(self.conn,), daemon=True).start()
        self.start_placement(self.my_board, callback=self.lan_placement_done, title_text="Gemileri Yerleştir (LAN)")

    def lan_placement_done(self):
        self.my_placement_done = True
        try:
            self._gonder("READY")
        except OSError:
            self._baglanti_koptu(self.conn, "Bağlantı koptu!")
            return
        if self.enemy_ready:
            self.start_lan_match()
        else:
            self.add_log("Yerleştirme onaylandı. Karşı taraf bekleniyor...")

    def start_lan_match(self):
        self.add_log("Oyun Başladı!" + (" Sıra sizde." if self.my_turn else " Karşı taraf bekleniyor."))
        self.draw_lan_ui()

    def draw_lan_ui(self):
        if self.lan_game_over: return
        self.setup_game_layout()
        
        self.draw_grid_with_headers(self.lf_my, self.m_buttons, cursor="arrow")
        self.draw_grid_with_headers(self.lf_enemy, self.e_buttons, cursor="crosshair", click_handler=self.lan_shoot)
        
        for log in self.game_logs: self.log_listbox.insert(tk.END, log)
        self.log_listbox.yview(tk.END)
        
        lf_info = tk.LabelFrame(self.right_col, text="Oyun Durumu:", font=("Helvetica", 10), bg="#f0f0f0", padx=10, pady=10)
        lf_info.pack(fill=tk.X, pady=5)
        
        turn_text = "SİZİN SIRANIZ" if self.my_turn else "KARŞI TARAF BEKLENİYOR..."
        turn_color = "green" if self.my_turn else "red"
        self.lan_info = tk.Label(lf_info, text=turn_text, font=("Helvetica", 11, "bold"), bg="#f0f0f0", fg=turn_color)
        self.lan_info.pack(pady=5)
        
        self.draw_abilities_ui(self.right_col, self.radars, self.torpedos)
        self.build_chat_ui(self.right_col)
        
        tk.Button(self.right_col, text="Bağlantıyı Kes", command=self.main_menu, bg="#e74c3c", fg="white").pack(side=tk.BOTTOM, fill=tk.X, pady=10)
        
        self.redraw_boards(self.my_board, self.m_buttons, self.enemy_board, self.e_buttons)

    def update_lan_turn_info(self, msg=None):
        if hasattr(self, 'lan_info') and self.lan_info.winfo_exists():
            if msg:
                self.lan_info.config(text=msg)
                return
            turn_text = "SİZİN SIRANIZ" if self.my_turn else "KARŞI TARAF BEKLENİYOR..."
            turn_color = "green" if self.my_turn else "red"
            self.lan_info.config(text=turn_text, fg=turn_color)

    def lan_shoot(self, r, c):
        if not self.my_turn or self.lan_game_over: return
        sel = self.ability_var.get()
        try:
            if sel == "Normal":
                if self.enemy_board[r][c] in ["X", "O"]: return
                self._gonder(f"SHOOT {r} {c}")
                self.my_turn = False
                self.update_lan_turn_info("Atış yapıldı, sonuç bekleniyor...")
            elif sel == "Radar":
                if self.radars <= 0: return
                self.radars -= 1
                self.update_abilities_ui(self.radars, self.torpedos)
                self._gonder(f"RADAR {r} {c}")
                self.my_turn = False
                self.update_lan_turn_info("Radar kullanıldı, sonuç bekleniyor...")
            elif sel == "Torpedo":
                if self.torpedos <= 0: return
                self.torpedos -= 1
                self.update_abilities_ui(self.radars, self.torpedos)
                self._gonder(f"TORPEDO {r} {c}")
                self.my_turn = False
                self.update_lan_turn_info("Torpido fırlatıldı, sonuç bekleniyor...")
        except OSError:
            self._baglanti_koptu(self.conn, "Bağlantı koptu!")

    def _gonder(self, mesaj):
        self.conn.sendall(paketle(mesaj))

    def lan_receive_thread(self, conn):
        okuyucu = MesajOkuyucu()
        try:
            while veri := conn.recv(1024):
                for satir in okuyucu.besle(veri):
                    self.root.after(0, self._mesaji_isle, satir, conn)
        except (OSError, UnicodeDecodeError):
            self.root.after(0, self._baglanti_koptu, conn, "Bağlantı koptu!")
        else:
            self.root.after(0, self._baglanti_koptu, conn, "Rakip bağlantıyı kesti.")

    def _baglanti_koptu(self, conn, mesaj):
        if self.lan_game_over or conn is not self.conn:
            return
        self.lan_game_over = True
        messagebox.showwarning("Bağlantı kesildi", mesaj)
        self.main_menu()

    def _mesaji_isle(self, data, conn):
        if self.lan_game_over or conn is not self.conn:
            return
        try:
            parts = data.split()
            if not parts: return
            cmd = parts[0]

            if cmd == "CHAT":
                msg = data[5:]
                self.display_chat("Düşman: ", "enemy")
                self.display_chat(msg + "\n", "normal")

            elif cmd == "READY":
                self.enemy_ready = True
                if self.my_placement_done:
                    self.start_lan_match()

            elif cmd == "SHOOT":
                r, c = int(parts[1]), int(parts[2])
                coord = self.get_coord_str(r, c)
                is_hit, _ = self.process_shoot(self.my_board, r, c)
                self.redraw_boards(self.my_board, self.m_buttons, self.enemy_board, self.e_buttons)

                if is_hit:
                    self.my_hits_taken += 1
                    self._gonder(f"RESULT {r} {c} {self.my_board[r][c]}")
                    self.add_log(f"Düşman -> {coord}: İSABET ETTİRDİ!")
                    if self.my_hits_taken >= self.total_ship_cells:
                        self._gonder("WIN")
                        self.lan_end_game("Kaybettiniz! Tüm gemileriniz battı.")
                    else:
                        self.my_turn = False
                        self.update_lan_turn_info("Karşı taraf isabet ettirdi! Tekrar atış yapıyor.")
                else:
                    self._gonder(f"RESULT {r} {c} O")
                    self.my_turn = True
                    self.add_log(f"Düşman -> {coord}: ISKALADI! (Normal)")
                    self.update_lan_turn_info()

            elif cmd == "RESULT":
                r, c, res = int(parts[1]), int(parts[2]), parts[3]
                coord = self.get_coord_str(r, c)
                self.enemy_board[r][c] = res
                self.redraw_boards(self.my_board, self.m_buttons, self.enemy_board, self.e_buttons)
                if res.startswith("X_"):
                    self.my_turn = True
                    self.add_log(f"Sen -> {coord}: İSABET! (Normal)")
                    self.update_lan_turn_info("İSABET! Tekrar atış yapın.")
                else:
                    self.my_turn = False
                    self.add_log(f"Sen -> {coord}: KARAVANA! (Normal)")
                    self.update_lan_turn_info()

            elif cmd == "RADAR":
                r, c = int(parts[1]), int(parts[2])
                coord = self.get_coord_str(r, c)
                self.add_log(f"Düşman -> {coord}: RADAR KULLANDI (4x4)")
                self.process_radar(self.my_board, r, c)
                states = []
                for i in range(4):
                    for j in range(4):
                        nr, nc = r+i, c+j
                        if 0<=nr<BOARD_SIZE and 0<=nc<BOARD_SIZE:
                            states.append(self.my_board[nr][nc])
                        else: states.append("~")
                self._gonder(f"RADAR_RES {r} {c} {'|'.join(states)}")
                self.my_turn = True
                self.redraw_boards(self.my_board, self.m_buttons, self.enemy_board, self.e_buttons)
                self.update_lan_turn_info()

            elif cmd == "RADAR_RES":
                r, c, states = int(parts[1]), int(parts[2]), parts[3].split('|')
                coord = self.get_coord_str(r, c)
                self.add_log(f"Sen -> {coord}: RADAR KULLANILDI (4x4)")
                idx = 0
                for i in range(4):
                    for j in range(4):
                        nr, nc = r+i, c+j
                        if 0<=nr<BOARD_SIZE and 0<=nc<BOARD_SIZE:
                            if self.enemy_board[nr][nc] not in ["X", "O"] and not self.enemy_board[nr][nc].startswith("X_"):
                                self.enemy_board[nr][nc] = states[idx]
                        idx += 1
                self.my_turn = False
                self.redraw_boards(self.my_board, self.m_buttons, self.enemy_board, self.e_buttons)
                self.update_lan_turn_info()

            elif cmd == "TORPEDO":
                r, c = int(parts[1]), int(parts[2])
                coord = self.get_coord_str(r, c)
                self.add_log(f"Düşman -> {coord}: TORPİDO FIRLATTI (3x3)")
                new_hits = self.process_torpedo(self.my_board, r, c)
                self.my_hits_taken += new_hits
                states = []
                for i in range(-1, 2):
                    for j in range(-1, 2):
                        nr, nc = r+i, c+j
                        if 0<=nr<BOARD_SIZE and 0<=nc<BOARD_SIZE: states.append(self.my_board[nr][nc])
                        else: states.append("~")

                self._gonder(f"TORP_RES {r} {c} {'|'.join(states)}")
                self.redraw_boards(self.my_board, self.m_buttons, self.enemy_board, self.e_buttons)
                if self.my_hits_taken >= self.total_ship_cells:
                    self._gonder("WIN")
                    self.lan_end_game("Kaybettiniz! Tüm gemileriniz battı.")
                else:
                    self.my_turn = True
                    self.update_lan_turn_info()

            elif cmd == "TORP_RES":
                r, c, states = int(parts[1]), int(parts[2]), parts[3].split('|')
                coord = self.get_coord_str(r, c)
                self.add_log(f"Sen -> {coord}: TORPİDO FIRLATILDI (3x3)")
                idx = 0
                for i in range(-1, 2):
                    for j in range(-1, 2):
                        nr, nc = r+i, c+j
                        if 0<=nr<BOARD_SIZE and 0<=nc<BOARD_SIZE:
                            self.enemy_board[nr][nc] = states[idx]
                        idx += 1
                self.my_turn = False
                self.redraw_boards(self.my_board, self.m_buttons, self.enemy_board, self.e_buttons)
                self.update_lan_turn_info()

            elif cmd == "WIN":
                self.lan_end_game("Tebrikler Kazandınız! Karşı tarafın tüm gemilerini batırdınız.")
        except (OSError, ValueError, IndexError):
            self._baglanti_koptu(conn, "Bağlantı koptu!")

    def lan_end_game(self, message):
        self.lan_game_over = True
        messagebox.showinfo("Oyun Bitti", message)
        self.main_menu()

if __name__ == "__main__":
    root = tk.Tk()
    app = BattleshipGame(root)
    root.mainloop()
