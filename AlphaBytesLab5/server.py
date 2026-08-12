import socket
import threading
import json
import time
from domino_shared import DominoGame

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

class DominoServer:
    def __init__(self):
        self.clients = []
        self.names = []
        self.game = None
        self.lock = threading.Lock()
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        self.sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        self.sock.bind(("", GAME_PORT))
        self.sock.listen(4)
        print(f"Server listening on port {GAME_PORT}")

    def broadcast_state(self):
        if not self.game:
            return
        state = {
            "type": "state",
            "game": {
                "players": self.game.players,
                "chain": self.game.chain,
                "current_player": self.game.current_player,
                "boneyard_len": len(self.game.boneyard),
                "names": self.game.names,
                "winner": self.game.winner(),
                "blocked": self.game.game_over_blocked(),
                "blocked_winner": self.game.blocked_winner() if self.game.game_over_blocked() else None
            }
        }
        print(f"Broadcasting state to {len(self.clients)} clients")
        for c in self.clients[:]:
            try:
                send_msg(c, state)
            except:
                self.clients.remove(c)

    def handle_client(self, sock, player_id):
        while True:
            msg = recv_msg(sock)
            if msg is None:
                print(f"Player {self.names[player_id]} disconnected.")
                return

            with self.lock:
                if self.game is None:
                    continue
                if msg["player"] != self.game.current_player:
                    continue

                try:
                    if msg["cmd"] == "play":
                        tile = tuple(msg["tile"])
                        side = msg["side"]
                        if self.game.place_tile(tile, side):
                            if tile in self.game.players[player_id]:
                                self.game.players[player_id].remove(tile)
                            else:
                                flipped = (tile[1], tile[0])
                                if flipped in self.game.players[player_id]:
                                    self.game.players[player_id].remove(flipped)
                            self.game.next_turn()
                            print(f"{self.names[player_id]} played {tile} on {side}")
                        else:
                            print(f"Invalid play from {self.names[player_id]}: {tile} on {side}")
                    elif msg["cmd"] == "draw":
                        drawn = self.game.draw(player_id)
                        print(f"{self.names[player_id]} drew {drawn}")
                    elif msg["cmd"] == "pass":
                        self.game.pass_turn()
                        print(f"{self.names[player_id]} passed")
                    self.broadcast_state()
                except Exception as e:
                    print(f"Error: {e}")
                    import traceback
                    traceback.print_exc()

    def run(self):
        print("Waiting for players (2–4 players).")
        print("Game will start 10 seconds after the 2nd player joins, or immediately when 4 players are connected.\n")
        start_time = None
        while len(self.clients) < 4:
            self.sock.settimeout(1.0)
            try:
                sock, addr = self.sock.accept()
                self.sock.settimeout(None)
                name_msg = recv_msg(sock)
                if name_msg is None:
                    continue
                name = name_msg["name"]
                self.clients.append(sock)
                self.names.append(name)
                player_id = len(self.clients) - 1
                send_msg(sock, {"type": "joined", "id": player_id})
                print(f"{name} joined from {addr[0]} (ID {player_id}) — total players: {len(self.clients)}")
                if len(self.clients) >= 2:
                    start_time = time.time()   # reset timer when a new player joins
            except socket.timeout:
                pass

            # Start game if we have at least 2 players and 10 seconds have passed since the last join
            if start_time is not None and len(self.clients) >= 2:
                if time.time() - start_time >= 10:
                    print(f"\nStarting game with {len(self.clients)} players after 10 seconds.\n")
                    break

        # If we exited because we reached 4 players, also start
        if len(self.clients) == 4:
            print("\nMaximum players (4) reached. Starting game.\n")

        self.game = DominoGame(len(self.clients), self.names)
        self.game.setup()
        print("Game initialized. Broadcasting state...")
        self.broadcast_state()

        for i, sock in enumerate(self.clients):
            threading.Thread(target=self.handle_client, args=(sock, i), daemon=True).start()

        while True:
            time.sleep(1)

if __name__ == "__main__":
    server = DominoServer()
    server.run()
