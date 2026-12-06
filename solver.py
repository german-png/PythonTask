import json
import os
from info_parser import get_neighbours, hex_distance

def build_path_map(solution_path, numbers, pairs):
    path_map = {}
    if not numbers:
        return path_map

    current_tracking_num = numbers[0]
    num_idx = 0

    for coord in solution_path:
        path_map[coord] = current_tracking_num
        if coord == pairs[current_tracking_num][1]:
            num_idx += 1
            if num_idx < len(numbers):
                current_tracking_num = numbers[num_idx]
    return path_map

class HexNumberlink:
    def __init__(self, size, board, walls = None):
        self.size = {"max_x": size["max_x"], "max_y": size["max_y"]}
        self.board = dict(board)
        self.walls = set(walls) if walls is not None else set()

        self.pairs = {}
        for coord, num in self.board.items():
            self.pairs.setdefault(num, []).append(coord)
        
        for num, coords in self.pairs.items():
            if len(coords) != 2:
                 raise ValueError(f"Цифра {num} должна встречаться ровно 2 раза, получено: {len(coords)}")

        self.numbers = sorted(self.pairs.keys())
        self.solutions = []
        self.visited = set()
        self.path_history = []
        self.stack = []
        self.steps = 0
        self.completed = False
        self.interrupted = False
        self.max_solutions = 1
        self.max_length = None

    def _make_frame(self, cur_pos, cur_num, num_index, line_len):
        return {
            "cur_pos": [cur_pos[0], cur_pos[1]],
            "cur_num": cur_num,
            "num_index": num_index,
            "line_len": line_len,
            "candidates": None,
            "cand_idx": 0,
            "advanced": False,
        }

    def _pop_top(self):
        frame = self.stack.pop()
        self.path_history.pop()
        self.visited.remove((frame["cur_pos"][0], frame["cur_pos"][1]))

    def save_checkpoint(self, checkpoint_path, ui_state=None):
        data = {
            "version": 1,
            "size": self.size,
            "board": [[x, y, num] for (x, y), num in sorted(self.board.items())],
            "walls": sorted([sorted([[c[0], c[1]] for c in wall]) for wall in self.walls]),
            "max_solutions": self.max_solutions,
            "max_length": self.max_length,
            "solutions": [[[x, y] for x, y in sol] for sol in self.solutions],
            "visited": [[x, y] for x, y in sorted(self.visited)],
            "path_history": [[x, y] for x, y in self.path_history],
            "stack": self.stack,
            "steps": self.steps,
            "completed": self.completed,
            "ui_state": ui_state or {},
        }

        parent = os.path.dirname(checkpoint_path)
        if parent:
            os.makedirs(parent, exist_ok=True)

        tmp_path = f"{checkpoint_path}.tmp"
        with open(tmp_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp_path, checkpoint_path)

    def solve(
        self,
        max_solutions=1,
        max_length=None,
        checkpoint_path=None,
        save_every=1000,
        step_limit=None,
        resume_state=False,
    ):
        if not resume_state:
            self.max_solutions = max_solutions
            self.max_length = max_length
            self.solutions = []
            self.visited = set()
            self.path_history = []
            self.stack = []
            self.steps = 0
            self.completed = False
            self.interrupted = False

            if not self.numbers or self.max_solutions == 0:
                self.completed = True
                if checkpoint_path:
                    self.save_checkpoint(checkpoint_path)
                return self.solutions

            first_number = self.numbers[0]
            start = self.pairs[first_number][0]

            self.visited.add(start)
            self.path_history.append(start)
            self.stack.append(self._make_frame(start, first_number, 0, 1))
        else:
            self.interrupted = False
            if self.completed:
                return self.solutions

        steps_in_run = 0
        try:
            while self.stack:
                if self.max_solutions is not None and len(self.solutions) >= self.max_solutions:
                    self.completed = True
                    break

                if step_limit is not None and steps_in_run >= step_limit:
                    self.interrupted = True
                    if checkpoint_path:
                        self.save_checkpoint(checkpoint_path)
                    return self.solutions

                self.steps += 1
                steps_in_run += 1

                frame = self.stack[-1]
                cur_pos = (frame["cur_pos"][0], frame["cur_pos"][1])
                cur_num = frame["cur_num"]
                num_index = frame["num_index"]
                line_len = frame["line_len"]
                cur_target = self.pairs[cur_num][1]

                if self.max_length is not None and line_len + hex_distance(cur_pos, cur_target) > self.max_length:
                    self._pop_top()
                    continue

                if cur_pos == cur_target:
                    if num_index == len(self.numbers) - 1:
                        self.solutions.append(list(self.path_history))
                        self._pop_top()
                    elif not frame["advanced"]:
                        frame["advanced"] = True
                        next_num = self.numbers[num_index + 1]
                        next_start = self.pairs[next_num][0]
                        if next_start in self.visited:
                            self._pop_top()
                        else:
                            self.visited.add(next_start)
                            self.path_history.append(next_start)
                            self.stack.append(self._make_frame(next_start, next_num, num_index + 1, 1))
                    else:
                        self._pop_top()
                    continue

                if frame["candidates"] is None:
                    cands = []
                    for neighbour in get_neighbours(cur_pos[0], cur_pos[1], self.size):
                        if neighbour in self.visited:
                            continue
                        if frozenset([cur_pos, neighbour]) in self.walls:
                            continue
                        if neighbour in self.board and neighbour != cur_target:
                            continue
                        cands.append([neighbour[0], neighbour[1]])
                    frame["candidates"] = cands

                if frame["cand_idx"] < len(frame["candidates"]):
                    nx, ny = frame["candidates"][frame["cand_idx"]]
                    frame["cand_idx"] += 1
                    nb = (nx, ny)
                    self.visited.add(nb)
                    self.path_history.append(nb)
                    self.stack.append(self._make_frame(nb, cur_num, num_index, line_len + 1))
                else:
                    self._pop_top()

                if checkpoint_path and save_every and self.steps % save_every == 0:
                    self.save_checkpoint(checkpoint_path)

            self.completed = True
            if checkpoint_path:
                self.save_checkpoint(checkpoint_path)
        except KeyboardInterrupt:
            self.interrupted = True
            if checkpoint_path:
                self.save_checkpoint(checkpoint_path)
            raise

        return self.solutions
    

def load_checkpoint(checkpoint_path):
    with open(checkpoint_path, 'r', encoding='utf-8') as f:
        data = json.load(f)

    size = data["size"]
    board = {(x, y): num for x, y, num in data["board"]}
    walls = {frozenset([(c1[0], c1[1]), (c2[0], c2[1])]) for c1, c2 in data["walls"]}

    solver = HexNumberlink(size, board, walls)
    solver.max_solutions = data["max_solutions"]
    solver.max_length = data["max_length"]
    solver.solutions = [[(x, y) for x, y in sol] for sol in data["solutions"]]
    solver.visited = {(x, y) for x, y in data["visited"]}
    solver.path_history = [(x, y) for x, y in data["path_history"]]
    solver.stack = data["stack"]
    solver.steps = data["steps"]
    solver.completed = data["completed"]

    ui_state = data.get("ui_state", {})
    return solver, ui_state