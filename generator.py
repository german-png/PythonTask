import random
from info_parser import get_neighbours
from solver import HexNumberlink

def generate_puzzle(
    max_x,
    max_y,
    num_pairs,
    num_walls=0,
    max_length=None,
    max_attempts=100,
    return_solution=False,
):
    if max_x < 0 or max_y < 0:
        raise ValueError("Размеры поля должны быть неотрицательными")
    if num_pairs < 0 or num_walls < 0:
        raise ValueError("Количество пар и перегородок должно быть неотрицательным")
    
    
    size = {"max_x": max_x, "max_y": max_y}
    all_cells = [(x, y) for x in range(max_x + 1) for y in range(max_y + 1)]

    if len(all_cells) < num_pairs * 2:
        raise ValueError("Поле слишком маленькое для заданного количества пар")
    if max_length is not None and max_length < 2 and num_pairs > 0:
        raise ValueError("Максимальная длина связи должна быть не менее 2")
    
    if num_pairs == 0:
        empty_walls = set()
        if num_walls > 0:
            edges = set()
            for c in all_cells:
                for nb in get_neighbours(c[0], c[1], size):
                    edges.add(frozenset([c, nb]))
            edge_list = list(edges)
            empty_walls = set(random.sample(edge_list, min(num_walls, len(edge_list))))
        return (size, {}, empty_walls, {}) if return_solution else (size, {}, empty_walls)

    upper_len = min(6, max_length) if max_length is not None else 6
    lower_len = min(1, upper_len)

    for _ in range(max_attempts):
        visited_global = set()
        paths = {}
        failed = False

        for num in range(1, num_pairs + 1):
            available_starts = [c for c in all_cells if c not in visited_global]
            if not available_starts:
                failed = True
                break

            start = random.choice(available_starts)
            current_path = [start]
            visited_global.add(start)

            target_length = random.randint(lower_len, upper_len)
            for _ in range(target_length - 1):
                cur_node = current_path[-1]
                neighbours = get_neighbours(cur_node[0], cur_node[1], size)
                free_neighbours = [n for n in neighbours if n not in visited_global]
                if not free_neighbours:
                    break
                next_node = random.choice(free_neighbours)
                current_path.append(next_node)
                visited_global.add(next_node)

            if len(current_path) < 2:
                failed = True
                break

            paths[num] = current_path

        if failed or len(paths) != num_pairs:
            continue

        board = {}
        path_edges = set()
        for num, path in paths.items():
            board[path[0]] = num
            board[path[-1]] = num
            for i in range(len(path) - 1):
                path_edges.add(frozenset([path[i], path[i + 1]]))

        candidate_walls = set()
        for cell in all_cells:
            for nb in get_neighbours(cell[0], cell[1], size):
                edge = frozenset([cell, nb])
                if edge not in path_edges:
                    candidate_walls.add(edge)

        wall_pool = list(candidate_walls)
        walls = set(random.sample(wall_pool, min(num_walls, len(wall_pool)))) if num_walls > 0 else set()

        solver = HexNumberlink(size, board, walls)
        if solver.solve(max_solutions=1, max_length=max_length):
            if return_solution:
                return size, board, walls, paths
            return size, board, walls

    raise RuntimeError("Не удалось сгенерировать решаемую карту с заданными параметрами")

def save_puzzle_to_file(file_path, size, board, walls):
    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(f"SIZE: {size['max_x']} {size['max_y']}\n\n")
        
        if walls:
            f.write("# Межклеточные перегородки\n")
            for wall in sorted(walls, key=lambda w: sorted(w)):
                c1, c2 = list(wall)
                f.write(f"WALL {c1[0]} {c1[1]} {c2[0]} {c2[1]}\n")
            f.write("\n")
            
        f.write("# Стартовые позиции цифр\n")
        for coord, num in sorted(board.items()):
            f.write(f"{coord[0]} {coord[1]} {num}\n")