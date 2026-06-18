
from info_parser import get_neighbours

class HexNumberlink:
    def __init__(self, size, board, walls = None):
        self.size = size
        self.board = board 
        self.walls = walls if walls is not None else set()

        self.pairs = {}
        for coord, num in board.items():
            self.pairs.setdefault(num, []).append(coord)
        
        self.numbers = sorted(list(self.pairs.keys()))

    def solve(self, max_solutions=1, max_length=None):
        self.max_solutions = max_solutions
        self.max_length = max_length
        self.sollutions = []
        self.visited = set()
        self.path_history = []

        if not self.numbers:
            return self.sollutions

        first_number = self.numbers[0]
        start = self.pairs[first_number][0]

        self.visited.add(start)
        self.path_history.append(start)

        self._backtrack(start, first_number, 0, current_line_len=1)
        return self.sollutions

    def _backtrack(self, cur_pos, cur_num, num_index, current_line_len):
        if len(self.sollutions) >= self.max_solutions:
            return
        
        if self.max_length is not None and current_line_len > self.max_length:
            return
        
        cur_target = self.pairs[cur_num][1]

        if cur_pos == cur_target:
            if num_index == len(self.numbers) - 1:
                self.sollutions.append(list(self.path_history))                     
                return
            else:
                next_num = self.numbers[num_index + 1]
                next_start = self.pairs[next_num][0]

                if next_start in self.visited:
                    return
                
                self.visited.add(next_start)
                self.path_history.append(next_start)  
                
                self._backtrack(next_start, next_num, num_index + 1, current_line_len=1)
                
                self.path_history.pop()   
                self.visited.remove(next_start)
                return
            
        for neighbour in get_neighbours(cur_pos[0], cur_pos[1], self.size):
            if neighbour in self.visited:
                continue

            if frozenset([cur_pos, neighbour]) in self.walls:
                continue

            if neighbour in self.board and neighbour != cur_target:
                continue
            
            self.visited.add(neighbour)
            self.path_history.append(neighbour)  
            
            self._backtrack(neighbour, cur_num, num_index, current_line_len + 1)
            
            self.path_history.pop()  
            self.visited.remove(neighbour)