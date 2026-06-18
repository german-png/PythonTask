import os
from info_parser import parsing_coordinates
from solver import HexNumberlink
from gui import run_gui
from generator import generate_puzzle, save_puzzle_to_file

def main():
    script_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(script_dir, 'input.txt') 
    
    GENERATE_NEW_MAP = True 
    
    if GENERATE_NEW_MAP:
        print("Генерация карты")
        size, my_board, walls = generate_puzzle(max_x=4, max_y=4, num_pairs=3, num_walls=4)
        save_puzzle_to_file(file_path, size, my_board, walls)
        print("Новая карта успешно сохранена в input.txt!")

    size, my_board, walls = parsing_coordinates(file_path)
    
    if size and my_board:
        solver = HexNumberlink(size, my_board, walls)
        solutions = solver.solve(max_solutions=50, max_length=10)
        
        if solutions:
            print(f"Найдено решений: {len(solutions)}")
            run_gui(size, my_board, solutions, solver.numbers, solver.pairs, walls)
        else:
            print("Решений не найдено")
    else:
        print("Не удалось прочесть или распарсить файл карты")

if __name__ == "__main__":
    main()