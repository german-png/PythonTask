import random
from info_parser import get_neighbours

def generate_puzzle(max_x, max_y, num_pairs, num_walls=0):
    size = {"max_x": max_x, "max_y": max_y}
    
    all_cells = [(x, y) for x in range(max_x + 1) for y in range(max_y + 1)]
    
    visited_global = set()
    paths = {}
    
    for num in range(1, num_pairs + 1):
        available_starts = [c for c in all_cells if c not in visited_global]
        if not available_starts:
            break
            
        start = random.choice(available_starts)
        current_path = [start]
        visited_global.add(start)
        
        target_length = random.randint(3, 6)
        
        for _ in range(target_length - 1):
            cur_node = current_path[-1]
            neighbours = get_neighbours(cur_node[0], cur_node[1], size)
            free_neighbours = [n for n in neighbours if n not in visited_global]
            
            if not free_neighbours:
                break 
                
            next_node = random.choice(free_neighbours)
            current_path.append(next_node)
            visited_global.add(next_node)
            
        if len(current_path) >= 2:
            paths[num] = current_path
        else:
            visited_global.remove(start)

    board = {}
    for num, path in paths.items():
        start_cell = path[0]
        end_cell = path[-1]
        board[start_cell] = num
        board[end_cell] = num

    walls = set()
    attempts = 0
    while len(walls) < num_walls and attempts < 100:
        attempts += 1
        cell1 = random.choice(all_cells)
        neighbours = get_neighbours(cell1[0], cell1[1], size)
        if not neighbours:
            continue
        cell2 = random.choice(neighbours)
        
        wall = frozenset([cell1, cell2])
        
        intersects_path = False
        for path in paths.values():
            for i in range(len(path) - 1):
                if (path[i] == cell1 and path[i+1] == cell2) or (path[i] == cell2 and path[i+1] == cell1):
                    intersects_path = True
                    break
            if intersects_path:
                break
                
        if not intersects_path:
            walls.add(wall)

    return size, board, walls

def save_puzzle_to_file(file_path, size, board, walls):
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(f"SIZE: {size['max_x']} {size['max_y']}\n\n")
        
        if walls:
            f.write("# Межклеточные перегородки\n")
            for wall in walls:
                c1, c2 = list(wall)
                f.write(f"WALL {c1[0]} {c1[1]} {c2[0]} {c2[1]}\n")
            f.write("\n")
            
        f.write("# Стартовые позиции цифр\n")
        for coord, num in board.items():
            f.write(f"{coord[0]} {coord[1]} {num}\n")