import random
import tkinter as tk 
from tkinter import messagebox

MAX_PIP = 6
HAND_SIZE = 7

# ---------------------------- Domino helpers ----------------------------

def all_tiles(max_pip=6):
    # Standard double-six set: (a,b) with a<=b
    tiles = []
    for a in range(max_pip + 1):
        for b in range(a, max_pip + 1):
            tiles.append((a, b))
    return tiles

def is_double(tile):
    return tile[0] == tile[1]

def tile_str(tile):
    return f"[{tile[0]}|{tile[1]}]"

def flip(tile):
    return (tile[1], tile[0])

def draw_domino(canvas, x, y, tile, size=60, orientation="H", direction=(1,0)):
    a, b = tile
    dx, dy = direction

    if orientation == "H":
        w, h = size*2, size
        canvas.create_rectangle(x, y, x+w, y+h, fill="white", outline="black", width=2)
        canvas.create_line(x+w/2, y, x+w/2, y+h, fill="black", width=2)
        draw_pips(canvas, x, y, w/2, h, a)
        draw_pips(canvas, x+w/2, y, w/2, h, b)

    elif orientation == "V":
        w, h = size, size*2
        canvas.create_rectangle(x, y, x+w, y+h, fill="white", outline="black", width=2)
        canvas.create_line(x, y+h/2, x+w, y+h/2, fill="black", width=2)
        draw_pips(canvas, x, y, w, h/2, a)
        draw_pips(canvas, x, y+h/2, w, h/2, b)

    # You can extend this with rotated versions if you want tiles to face left or up.



def draw_pips(canvas, x, y, w, h, num):
    positions = {
        0: [],
        1: [(0.5,0.5)],
        2: [(0.25,0.25),(0.75,0.75)],
        3: [(0.25,0.25),(0.5,0.5),(0.75,0.75)],
        4: [(0.25,0.25),(0.75,0.25),(0.25,0.75),(0.75,0.75)],
        5: [(0.25,0.25),(0.75,0.25),(0.5,0.5),(0.25,0.75),(0.75,0.75)],
        6: [(0.25,0.25),(0.75,0.25),(0.25,0.5),(0.75,0.5),(0.25,0.75),(0.75,0.75)]
    }
    for px, py in positions[num]:
        cx, cy = x + px*w, y + py*h
        r = 5
        canvas.create_oval(cx-r, cy-r, cx+r, cy+r, fill="black")


# ---------------------------- UI: colorful background ----------------------------

class ColorfulBackground(tk.Canvas):
    def __init__(self, master, **kwargs):
        super().__init__(master, highlightthickness=0, **kwargs)
        self.bind("<Configure>", self._redraw)

    def _redraw(self, _event=None, bands=10, circles=20, dots=150):
        self.delete("all")
        w = self.winfo_width()
        h = self.winfo_height()
        if w <= 2 or h <= 2:
            return

        # Gradient-like bands
        for i in range(bands):
            y0 = int(i * h / bands)
            y1 = int((i + 1) * h / bands)
            c = self._rand_pastel(i)
            self.create_rectangle(0, y0, w, y1, fill=c, outline="")

        # Floating translucent-ish circles
        for _ in range(circles):
            r = random.randint(30, 120)
            x = random.randint(-r, w + r)
            y = random.randint(-r, h + r)
            c = self._rand_soft()
            self.create_oval(x - r, y - r, x + r, y + r, fill=c, outline="")

        # Subtle confetti dots
        for _ in range(dots):
            x = random.randint(0, w)
            y = random.randint(0, h)
            r = random.randint(1, 3)
            self.create_oval(x - r, y - r, x + r, y + r, fill=self._rand_bright(), outline="")

    def _rand_pastel(self, seed):
        rng = random.Random(seed + 12345)
        r = rng.randint(170, 240)
        g = rng.randint(170, 240)
        b = rng.randint(170, 240)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _rand_soft(self):
        r = random.randint(190, 255)
        g = random.randint(190, 255)
        b = random.randint(190, 255)
        return f"#{r:02x}{g:02x}{b:02x}"

    def _rand_bright(self):
        r = random.randint(80, 255)
        g = random.randint(80, 255)
        b = random.randint(80, 255)
        return f"#{r:02x}{g:02x}{b:02x}"

# ---------------------------- Game logic ----------------------------

class DominoGame:
    def __init__(self, num_players):
        self.num_players = num_players
        self.players = [[] for _ in range(num_players)]  # hands
        self.names = [f"Player {i+1}" for i in range(num_players)]
        self.boneyard = []
        self.chain = []  # list of tiles placed in order (oriented)
        self.current_player = 0
        self.passes_in_row = 0
        self.draw_counts = [0] * num_players   # track draws per player
        self.max_draws = 10                     # set a limit (example: 3 draws)

    def setup(self):
            tiles = all_tiles(MAX_PIP)
            random.shuffle(tiles)

            # Deal hands
            self.players = [[] for _ in range(self.num_players)]
            idx = 0
            for p in range(self.num_players):
                self.players[p] = tiles[idx:idx + HAND_SIZE]
                idx += HAND_SIZE

            # Remaining tiles go to boneyard
            self.boneyard = tiles[idx:]

            # Starter: highest double (e.g. [6,6])
            starter = None
            for pip in range(MAX_PIP, -1, -1):
                target = (pip, pip)
                for p in range(self.num_players):
                    if target in self.players[p]:
                        starter = (p, target)
                        break
                if starter:
                    break

            if starter:
                player, tile = starter
                self.current_player = player
                self.players[player].remove(tile)
                self.chain = [tile]
            else:
                # If no one has a double, just start with first player's first tile
                self.chain = [self.players[0].pop()]
                self.current_player = ArithmeticError
    
    def ends(self):
        if not self.chain:
            return None, None
        left = self.chain[0][0]
        right = self.chain[-1][1]
        return left, right

    def can_play(self, tile):
        if not self.chain:
            return True
        left, right = self.ends()
        a, b = tile
        return a == left or b == left or a == right or b == right

    # 🔥 Replace your place_tile with this cleaner version
    def place_tile(self, tile, side):
        success = False
        if not self.chain:
            self.chain = [tile]
            success = True
        elif side == "L":
            left_end = self.chain[0][0]
            if tile[0] == left_end:
                self.chain.insert(0, flip(tile))
                success = True
            elif tile[1] == left_end:
                self.chain.insert(0, tile)
                success = True
        elif side == "R":
            right_end = self.chain[-1][1]
            if tile[0] == right_end:
                self.chain.append(tile)
                success = True
            elif tile[1] == right_end:
                self.chain.append(flip(tile))
                success = True
        if success:
            self.reset_passes()
        return success

    def draw(self, player_idx):
        # Check if player has reached max draws
        if self.draw_counts[player_idx] >= self.max_draws:
            return None   # no more draws allowed

        if not self.boneyard:
            return None   # boneyard empty

        tile = self.boneyard.pop()
        self.players[player_idx].append(tile)
        self.draw_counts[player_idx] += 1   # increment draw count
        return tile


    def next_turn(self):
        self.current_player = (self.current_player + 1) % self.num_players

    # 🆕 Add proper pass handling
    def pass_turn(self):
        self.passes_in_row += 1
        self.next_turn()

    def reset_passes(self):
        self.passes_in_row = 0

    def winner(self):
        for i, hand in enumerate(self.players):
            if len(hand) == 0:
                return i
        return None

    def game_over_blocked(self):
        # If everyone passes in a row with empty boneyard, game is blocked
        return self.passes_in_row >= self.num_players and len(self.boneyard) == 0

    # 🆕 Add scoring for blocked games
    def blocked_winner(self):
        scores = [sum(a+b for a, b in hand) for hand in self.players]
        return min(range(self.num_players), key=lambda i: scores[i])
# ---------------------------- Tkinter App ----------------------------

class DominoApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Dominoes (iMessage-style vibe)")
        self.geometry("1100x700")
        self.minsize(900, 600)

        self.game = None
        self.selected_tile = None

        # Background canvas
        self.bg = ColorfulBackground(self)
        self.bg.pack(fill="both", expand=True)

        # Main overlay frame
        self.ui = tk.Frame(self.bg, bg="#000000", bd=0)
        self.ui_window = self.bg.create_window(0, 0, anchor="nw", window=self.ui)

        self.bg.bind("<Configure>", self._sync_ui_window)

        # Start screen
        self._build_start_screen()

    def _sync_ui_window(self, event=None):
        self.bg.coords(self.ui_window, 0, 0)
        self.ui.configure(width=self.bg.winfo_width(), height=self.bg.winfo_height())

    def _build_start_screen(self):
        for w in self.ui.winfo_children():
            w.destroy()

        card = tk.Frame(self.ui, bg="#111827")
        card.place(relx=0.5, rely=0.5, anchor="center")

        title = tk.Label(card, text="Dominoes", font=("Helvetica", 28, "bold"), fg="white", bg="#111827")
        title.grid(row=0, column=0, columnspan=2, padx=30, pady=(25, 10))

        subtitle = tk.Label(
            card,
            text="Pick players. Game starts with whoever has [6|6].",
            font=("Helvetica", 15),
            fg="#cbd5e1",
            bg="#111827",
        )
        subtitle.grid(row=1, column=0, columnspan=2, padx=30, pady=(0, 20))

        tk.Label(card, text="Number of players:", font=("Helvetica", 12, "bold"), fg="white", bg="#111827")\
            .grid(row=2, column=0, padx=(30, 10), pady=10, sticky="e")

        self.players_var = tk.IntVar(value=2)
        spin = tk.Spinbox(card, from_=2, to=4, width=5, textvariable=self.players_var, font=("Helvetica", 12))
        spin.grid(row=2, column=1, padx=(10, 30), pady=10, sticky="w")

        btn = tk.Button(
            card,
            text="Start Game",
            font=("Helvetica", 14, "bold"),
            bg="#22c55e",
            fg="black",
            activebackground="#16a34a",
            padx=18, pady=10,
            command=self.start_game
        )
        btn.grid(row=3, column=0, columnspan=2, padx=30, pady=(15, 25))

    def start_game(self):
        n = int(self.players_var.get())
        self.game = DominoGame(n)
        self.game.setup()
        self.selected_tile = None
        self._build_game_screen()

    def _build_game_screen(self):
        for w in self.ui.winfo_children():
            w.destroy()

        # Background fills the whole screen
        bg = ColorfulBackground(self.ui)
        bg.pack(fill="both", expand=True)

        # Top bar sits on top of background
        top = tk.Frame(bg, bg="#0f172a")
        top.pack(fill="x", padx=18, pady=12)

        self.turn_label = tk.Label(top, text="", font=("Helvetica", 14, "bold"), fg="white", bg="#0f172a")
        self.turn_label.pack(side="left", padx=12, pady=8)

        self.ends_label = tk.Label(top, text="", font=("Helvetica", 12), fg="#cbd5e1", bg="#0f172a")
        self.ends_label.pack(side="left", padx=12)

        self.boneyard_label = tk.Label(top, text="", font=("Helvetica", 12), fg="#cbd5e1", bg="#0f172a")
        self.boneyard_label.pack(side="right", padx=12)

        restart = tk.Button(top, text="Restart", command=self.start_game, bg="#38bdf8", fg="black", padx=12, pady=6)
        restart.pack(side="right", padx=8)

        # Center board
        board_card = tk.Frame(bg, bg="#111827")
        board_card.pack(fill="both", expand=True, padx=30, pady=(0, 12))

        tk.Label(board_card, text="Board", font=("Helvetica", 14, "bold"), fg="white", bg="#111827")\
            .pack(anchor="w", padx=14, pady=(12, 8))
        #board size controller
        self.chain_canvas = tk.Canvas(board_card, bg="#0b1220", height=310,width=900)
        self.chain_canvas.pack(fill="x", expand=True, padx=40, pady=(0, 12))


        # Controls area
        controls = tk.Frame(board_card, bg="#111827")
        controls.pack(fill="x", padx=14, pady=(0, 12))

        self.play_left_btn = tk.Button(
            controls, text="Play Left", bg="#a78bfa", fg="black",
            command=lambda: self.play_selected("L"), padx=12, pady=8
        )
        self.play_left_btn.pack(side="left", padx=(0, 10))

        self.play_right_btn = tk.Button(
            controls, text="Play Right", bg="#fbbf24", fg="black",
            command=lambda: self.play_selected("R"), padx=12, pady=8
        )
        self.play_right_btn.pack(side="left", padx=(0, 10))

        self.draw_btn = tk.Button(
            controls, text="Draw", bg="#34d399", fg="black",
            command=self.draw_tile, padx=12, pady=8
        )
        self.draw_btn.pack(side="left", padx=(0, 10))

        self.pass_btn = tk.Button(
            controls, text="Pass", bg="#fb7185", fg="black",
            command=self.pass_turn, padx=12, pady=8
        )
        self.pass_btn.pack(side="left", padx=(0, 10))

        self.info_label = tk.Label(controls, text="", font=("Helvetica", 12), fg="#cbd5e1", bg="#111827")
        self.info_label.pack(side="left", padx=14)

        # Hand area
        hand_card = tk.Frame(bg, bg="#0f172a")
        hand_card.pack(fill="x", padx=18, pady=(0, 18))

        tk.Label(hand_card, text="Your Hand (click a tile to select it)", font=("Helvetica", 12, "bold"),
                 fg="white", bg="#0f172a").pack(anchor="w", padx=14, pady=(12, 6))

        self.hand_frame = tk.Frame(hand_card, bg="#0f172a")
        self.hand_frame.pack(fill="x",expand=True, padx=14, pady=(0, 12))

        # Bottom: other players counts
        self.counts_label = tk.Label(bg, text="", font=("Helvetica", 12, "bold"),
                             fg="white", bg="#000000")
        self.counts_label.pack(pady=(0, 10))        # Initial render
        self.render()

        # Announce starter
        messagebox.showinfo(
            "Starting Player",
            f"{self.game.names[self.game.current_player]} had [6|6] and starts.\n"
            f"[6|6] has been placed on the board."
        )

    def render(self):
        g = self.game
        cp = g.current_player

        left, right = g.ends()
        self.turn_label.config(text=f"Turn: {g.names[cp]}")
        self.ends_label.config(text=f"Open ends: {left} ... {right}")
        self.boneyard_label.config(text=f"Boneyard: {len(g.boneyard)} tiles")

        # Clear canvas
        self.chain_canvas.delete("all")

        # --- Auto-resize canvas based on chain length ---
        size = 40
        step_x = 85   # horizontal spacing between tiles
        step_y = 90   # vertical spacing between rows
        tiles_per_row = 10   # how many tiles fit in one row

        rows_needed = (len(g.chain) // tiles_per_row) + 1
        canvas_height = rows_needed * step_y + 100
        self.chain_canvas.config(height=canvas_height)

        # Starting position
        x, y = 50, 50

        # Draw tiles row by row
        for i, tile in enumerate(g.chain):
            orientation = "V" if tile[0] == tile[1] else "H"
            draw_domino(self.chain_canvas, x, y, tile, size=size, orientation=orientation)

            # Advance position
            x += step_x
            if (i + 1) % tiles_per_row == 0:
                x = 50
                y += step_y

        # Hand buttons
        for w in self.hand_frame.winfo_children():
            w.destroy()

        hand = g.players[cp]
        hand_sorted = sorted(hand, key=lambda t: (t[0] + t[1], t[0], t[1]))

        for tile in hand_sorted:
            txt = tile_str(tile)
            is_sel = (self.selected_tile == tile)

            btn = tk.Button(
                self.hand_frame,
                text=txt,
                font=("Consolas", 13, "bold"),
                relief="solid",
                bd=2,
                padx=10, pady=8,
                bg=("#60a5fa" if is_sel else "#e2e8f0"),
                fg=("white" if is_sel else "black"),
                command=lambda t=tile: self.select_tile(t)
            )
            btn.pack(side="left", padx=6, pady=6)

        # Other players counts
        counts = []
        for i in range(g.num_players):
            if i == cp:
                continue
            counts.append(f"{g.names[i]}: {len(g.players[i])} tiles")
        self.counts_label.config(text=" | ".join(counts) if counts else "")

        # Info message
        if self.selected_tile is None:
            self.info_label.config(text="Select a tile to play.")
        else:
            playable = g.can_play(self.selected_tile)
            self.info_label.config(text=("Playable ✅" if playable else "Not playable ❌"))

        # End-of-game checks
        winner = g.winner()
        if winner is not None:
            messagebox.showinfo("Game Over", f"{g.names[winner]} wins!")
            self._build_start_screen()
            return

        if g.game_over_blocked():
            # Simple blocked resolution: winner is lowest pip sum
            sums = [(i, sum(a + b for (a, b) in g.players[i])) for i in range(g.num_players)]
            sums.sort(key=lambda x: x[1])
            best_i, best_sum = sums[0]
            messagebox.showinfo("Blocked", f"No more moves.\nWinner (lowest sum) is {g.names[best_i]} with {best_sum}.")
            self._build_start_screen()
            return

    def select_tile(self, tile):
        # Toggle selection
        if self.selected_tile == tile:
            self.selected_tile = None
        else:
            self.selected_tile = tile
        self.render()

    def play_selected(self, side):
        g = self.game
        cp = g.current_player
        if self.selected_tile is None:
            return

        tile = self.selected_tile

        # Must be in hand
        if tile not in g.players[cp]:
            self.selected_tile = None
            self.render()
            return

        # Try place
        ok = g.place_tile(tile, side)
        if not ok:
            messagebox.showwarning("Invalid Move", f"{tile_str(tile)} can't be played on that side.")
            return

        # Remove from hand
        g.players[cp].remove(tile)
        self.selected_tile = None
        g.passes_in_row = 0
        g.next_turn()
        self.render()

    def draw_tile(self):
        g = self.game
        cp = g.current_player
        t = g.draw(cp)
        if t is None:
            if g.draw_counts[cp] >= g.max_draws:
                messagebox.showinfo("No More Draws", f"{g.names[cp]} has reached the draw limit.")
            else:
                messagebox.showinfo("No Tiles", "Boneyard is empty.")
        else:
            messagebox.showinfo("Drew Tile", f"{g.names[cp]} drew {tile_str(t)}.")
        self.render()

    def pass_turn(self):
        g = self.game
        cp = g.current_player

        # Passing is allowed, but if you *can* play, we warn (still let you pass if you insist)
        if any(g.can_play(t) for t in g.players[cp]):
            if not messagebox.askyesno("You can play!", "You have a playable tile. Pass anyway?"):
                return

        g.passes_in_row += 1
        g.next_turn()
        self.selected_tile = None
        self.render()

# ---------------------------- Run ----------------------------

if __name__ == "__main__":
    app = DominoApp()
    app.mainloop()
