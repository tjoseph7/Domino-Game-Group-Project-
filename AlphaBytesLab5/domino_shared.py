import random

MAX_PIP = 6
HAND_SIZE = 7

def all_tiles(max_pip=6):
    tiles = []
    for a in range(max_pip + 1):
        for b in range(a, max_pip + 1):
            tiles.append((a, b))
    return tiles

def flip(tile):
    return (tile[1], tile[0])

class DominoGame:
    def __init__(self, num_players, names=None):
        self.num_players = num_players
        self.names = names or [f"Player {i+1}" for i in range(num_players)]
        self.players = [[] for _ in range(num_players)]
        self.boneyard = []
        self.chain = []
        self.current_player = 0
        self.passes_in_row = 0
        self.draw_counts = [0] * num_players
        self.max_draws = 5

    def setup(self):
        target = (MAX_PIP, MAX_PIP)
        while True:
            tiles = all_tiles(MAX_PIP)
            random.shuffle(tiles)

            self.players = [[] for _ in range(self.num_players)]
            self.chain = []
            self.passes_in_row = 0

            idx = 0
            for p in range(self.num_players):
                self.players[p] = tiles[idx:idx + HAND_SIZE]
                idx += HAND_SIZE
            self.boneyard = tiles[idx:]

            starter = None
            for p in range(self.num_players):
                if target in self.players[p]:
                    starter = p
                    break

            if starter is not None:
                self.current_player = starter
                self.players[starter].remove(target)
                self.chain = [target]
                return

    def ends(self):
        if not self.chain:
            return None, None
        return self.chain[0][0], self.chain[-1][1]

    def can_play(self, tile):
        if not self.chain:
            return True
        left, right = self.ends()
        a, b = tile
        return a == left or b == left or a == right or b == right

    def place_tile(self, tile, side):
        if not self.chain:
            self.chain = [tile]
            self.reset_passes()
            return True
        if side == "L":
            left_end = self.chain[0][0]
            if tile[0] == left_end:
                self.chain.insert(0, flip(tile))
                self.reset_passes()
                return True
            elif tile[1] == left_end:
                self.chain.insert(0, tile)
                self.reset_passes()
                return True
        elif side == "R":
            right_end = self.chain[-1][1]
            if tile[0] == right_end:
                self.chain.append(tile)
                self.reset_passes()
                return True
            elif tile[1] == right_end:
                self.chain.append(flip(tile))
                self.reset_passes()
                return True
        return False

    def draw(self, player_idx):
        if self.draw_counts[player_idx] >= self.max_draws:
            return None
        if not self.boneyard:
            return None
        tile = self.boneyard.pop()
        self.players[player_idx].append(tile)
        self.draw_counts[player_idx] += 1
        return tile

    def pass_turn(self):
        self.passes_in_row += 1
        self.current_player = (self.current_player + 1) % self.num_players

    def reset_passes(self):
        self.passes_in_row = 0

    def next_turn(self):
        self.current_player = (self.current_player + 1) % self.num_players

    def winner(self):
        for i, hand in enumerate(self.players):
            if len(hand) == 0:
                return i
        return None

    def game_over_blocked(self):
        return self.passes_in_row >= self.num_players and len(self.boneyard) == 0

    def blocked_winner(self):
        scores = [sum(a+b for a,b in hand) for hand in self.players]
        return min(range(self.num_players), key=lambda i: scores[i])
