import tkinter as tk
from tkinter import messagebox, simpledialog
import socket
import threading
import json
from fourplayer import ColorfulBackground, draw_domino, tile_str

GAME_PORT = 5555

def send_msg(sock, msg):
    data = json.dumps(msg) + "\n"
    sock.sendall(data.encode())

def recv_msg(sock):
    buffer = ""
    while "\n" not in buffer:
        data = sock.recv(4096).decode()
        if not data:
            return None
        buffer += data
    line, _, buffer = buffer.partition("\n")
    return json.loads(line)

class DominoClient:
    def __init__(self, root, server_ip, player_name):
        self.root = root
        self.running = True
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.connect((server_ip, GAME_PORT))
        print("Connected to server")

        send_msg(self.sock, {"name": player_name})
        resp = recv_msg(self.sock)
        self.player_id = resp["id"]
        print(f"Assigned player ID: {self.player_id}")
        self.game_state = None
        self.selected_tile = None
        self.game_started = False   # to show start message once

        threading.Thread(target=self.receive_loop, daemon=True).start()
        self.build_gui()
        self.root.after(100, self.poll)

    def receive_loop(self):
        while self.running:
            msg = recv_msg(self.sock)
            if msg is None:
                print("Server disconnected")
                break
            if msg["type"] == "state":
                self.game_state = msg["game"]
                print("Received game state update")
                if "players" in self.game_state and self.player_id < len(self.game_state["players"]):
                    print(f"My hand has {len(self.game_state['players'][self.player_id])} tiles")
                else:
                    print("Game state missing players or invalid player ID")
            else:
                print("Unknown message type:", msg.get("type"))

    def build_gui(self):
        self.root.title("Dominoes - Multiplayer")
        self.bg = ColorfulBackground(self.root)
        self.bg.pack(fill="both", expand=True)

        top = tk.Frame(self.bg, bg="#0f172a")
        top.pack(fill="x", padx=18, pady=12)
        self.turn_label = tk.Label(top, text="Waiting for game...", font=("Helvetica", 14, "bold"), fg="white", bg="#0f172a")
        self.turn_label.pack(side="left", padx=12, pady=8)
        self.ends_label = tk.Label(top, text="", font=("Helvetica", 12), fg="#cbd5e1", bg="#0f172a")
        self.ends_label.pack(side="left", padx=12)
        self.boneyard_label = tk.Label(top, text="", font=("Helvetica", 12), fg="#cbd5e1", bg="#0f172a")
        self.boneyard_label.pack(side="right", padx=12)
        tk.Button(top, text="Disconnect", command=self.disconnect, bg="#38bdf8", fg="black").pack(side="right", padx=8)

        # Add player count label
        self.player_count_label = tk.Label(top, text="Players: 0", font=("Helvetica", 10), fg="#cbd5e1", bg="#0f172a")
        self.player_count_label.pack(side="right", padx=12)

        board_card = tk.Frame(self.bg, bg="#111827")
        board_card.pack(fill="both", expand=True, padx=30, pady=(0,12))
        tk.Label(board_card, text="Board", font=("Helvetica",14,"bold"), fg="white", bg="#111827").pack(anchor="w", padx=14, pady=(12,8))
        self.chain_canvas = tk.Canvas(board_card, bg="#0b1220", height=310)
        self.chain_canvas.pack(fill="x", expand=True, padx=40, pady=(0,12))

        controls = tk.Frame(board_card, bg="#111827")
        controls.pack(fill="x", padx=14, pady=(0,12))
        self.play_left_btn = tk.Button(controls, text="Play Left", bg="#a78bfa", command=self.play_left)
        self.play_left_btn.pack(side="left", padx=(0,10))
        self.play_right_btn = tk.Button(controls, text="Play Right", bg="#fbbf24", command=self.play_right)
        self.play_right_btn.pack(side="left", padx=(0,10))
        self.draw_btn = tk.Button(controls, text="Draw", bg="#34d399", command=self.draw_tile)
        self.draw_btn.pack(side="left", padx=(0,10))
        self.pass_btn = tk.Button(controls, text="Pass", bg="#fb7185", command=self.pass_turn)
        self.pass_btn.pack(side="left", padx=(0,10))
        self.info_label = tk.Label(controls, text="Select a tile", font=("Helvetica",12), fg="#cbd5e1", bg="#111827")
        self.info_label.pack(side="left", padx=14)

        hand_card = tk.Frame(self.bg, bg="#0f172a")
        hand_card.pack(fill="x", padx=18, pady=(0,18))
        tk.Label(hand_card, text="Your Hand (click a tile)", font=("Helvetica",12,"bold"), fg="white", bg="#0f172a").pack(anchor="w", padx=14, pady=(12,6))
        self.hand_frame = tk.Frame(hand_card, bg="#0f172a")
        self.hand_frame.pack(fill="x", padx=14, pady=(0,12))

        self.counts_label = tk.Label(self.bg, text="", font=("Helvetica",12,"bold"), fg="white", bg="#000000")
        self.counts_label.pack(pady=(0,10))

    def render_from_state(self):
        if not self.game_state:
            self.turn_label.config(text="Waiting for game to start...")
            return
        s = self.game_state
        players = s.get("players", [])
        chain = s.get("chain", [])
        current = s.get("current_player", -1)
        names = s.get("names", [])
        boneyard_len = s.get("boneyard_len", 0)

        # Update player count
        self.player_count_label.config(text=f"Players: {len(players)}")

        # Show starting player message once
        if not self.game_started and chain:
            # Check if the first tile is a double (should be [6|6] from setup)
            first_tile = chain[0]
            if first_tile[0] == first_tile[1]:  # it's a double
                starter_name = names[current] if 0 <= current < len(names) else "Unknown"
                messagebox.showinfo("Starting Player", 
                                    f"{starter_name} had [{first_tile[0]}|{first_tile[0]}] and starts.\n"
                                    f"The tile has been placed on the board.")
                self.game_started = True

        self.turn_label.config(text=f"Turn: {names[current] if 0 <= current < len(names) else 'Unknown'}")
        if chain:
            left, right = chain[0][0], chain[-1][1]
            self.ends_label.config(text=f"Open ends: {left} ... {right}")
        else:
            self.ends_label.config(text="Open ends: - ... -")
        self.boneyard_label.config(text=f"Boneyard: {boneyard_len}")

        # Draw chain
        self.chain_canvas.delete("all")
        size = 40
        step_x, step_y = 85, 95
        tiles_per_row = 12
        rows_needed = (len(chain) // tiles_per_row) + 1
        self.chain_canvas.config(height=rows_needed * step_y + 100)
        x, y = 50, 50
        for i, tile in enumerate(chain):
            orientation = "V" if tile[0]==tile[1] else "H"
            draw_domino(self.chain_canvas, x, y, tile, size=size, orientation=orientation)
            x += step_x
            if (i+1) % tiles_per_row == 0:
                x = 50
                y += step_y

        # Hand buttons
        for w in self.hand_frame.winfo_children():
            w.destroy()
        if 0 <= self.player_id < len(players):
            my_hand = players[self.player_id]
            print(f"Rendering hand: {len(my_hand)} tiles")   # debug
            for tile in sorted(my_hand, key=lambda t: (t[0]+t[1], t[0], t[1])):
                txt = tile_str(tile)
                is_sel = (self.selected_tile == tile)
                btn = tk.Button(self.hand_frame, text=txt, font=("Consolas",13,"bold"),
                                relief="solid", bd=2, padx=10, pady=8,
                                bg=("#60a5fa" if is_sel else "#e2e8f0"),
                                fg=("white" if is_sel else "black"),
                                command=lambda t=tile: self.select_tile(t))
                btn.pack(side="left", padx=6, pady=6)
        else:
            print(f"Invalid player ID: {self.player_id} / {len(players)}")

        # Other players counts
        counts = []
        for i in range(len(players)):
            if i != self.player_id:
                counts.append(f"{names[i] if i < len(names) else f'P{i}'}: {len(players[i])}")
        self.counts_label.config(text=" | ".join(counts))

        # Info label
        if self.selected_tile is None:
            self.info_label.config(text="Click a tile to select it")
        else:
            if chain:
                left_end, right_end = chain[0][0], chain[-1][1]
                a,b = self.selected_tile
                playable = (a==left_end or b==left_end or a==right_end or b==right_end)
                self.info_label.config(text=("Playable ✅" if playable else "Not playable ❌"))
            else:
                self.info_label.config(text="Playable ✅")

        # Force UI update
        self.root.update_idletasks()

        # Game over
        if s.get("winner") is not None:
            messagebox.showinfo("Game Over", f"{names[s['winner']]} wins!")
            self.disconnect()
        elif s.get("blocked"):
            wname = names[s.get("blocked_winner", 0)] if s.get("blocked_winner") is not None else "Unknown"
            messagebox.showinfo("Blocked", f"No more moves.\nWinner (lowest sum) is {wname}.")
            self.disconnect()

    def poll(self):
        if self.game_state:
            self.render_from_state()
        if self.running:
            self.root.after(100, self.poll)

    def select_tile(self, tile):
        if self.selected_tile == tile:
            self.selected_tile = None
        else:
            self.selected_tile = tile
        self.render_from_state()

    def play_left(self):
        if self.selected_tile is None:
            messagebox.showwarning("No tile", "Select a tile first")
            return
        send_msg(self.sock, {
            "cmd": "play",
            "player": self.player_id,
            "tile": self.selected_tile,
            "side": "L"
        })
        self.selected_tile = None

    def play_right(self):
        if self.selected_tile is None:
            messagebox.showwarning("No tile", "Select a tile first")
            return
        send_msg(self.sock, {
            "cmd": "play",
            "player": self.player_id,
            "tile": self.selected_tile,
            "side": "R"
        })
        self.selected_tile = None

    def draw_tile(self):
        send_msg(self.sock, {"cmd": "draw", "player": self.player_id})

    def pass_turn(self):
        send_msg(self.sock, {"cmd": "pass", "player": self.player_id})

    def disconnect(self):
        self.running = False
        self.sock.close()
        self.root.quit()

def main():
    root = tk.Tk()
    root.withdraw()
    server_ip = simpledialog.askstring("Connect", "Enter server IP address:", parent=root)
    if not server_ip:
        return
    player_name = simpledialog.askstring("Your name", "Enter your name:", parent=root)
    if not player_name:
        player_name = "Anonymous"
    root.deiconify()
    DominoClient(root, server_ip, player_name)
    root.mainloop()

if __name__ == "__main__":
    main()
