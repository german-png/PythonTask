import os
import argparse
import json
import sys

from functools import partial
from cui import run_cui
from info_parser import parsing_coordinates
from solver import HexNumberlink, load_checkpoint
from gui import run_gui
from generator import generate_puzzle, save_puzzle_to_file


def arg_parser(file_path, default_checkpoint):
    parser = argparse.ArgumentParser(
        description="Шестиугольный Numberlink: генератор и решатель с поддержкой CUI/GUI и возобновления работы."
    )
    parser.add_argument("-i", "--input", default=file_path, help="Путь к файлу карты")
    parser.add_argument("-g", "--generate", action="store_true", help="Сгенерировать новую карту и сохранить её в --input")
    parser.add_argument("--max-x", type=int, default=4, help="Максимальный индекс X при генерации (по умолчанию 4)")
    parser.add_argument("--max-y", type=int, default=4, help="Максимальный индекс Y при генерации (по умолчанию 4)")
    parser.add_argument("--pairs", type=int, default=3, help="Количество пар при генерации (по умолчанию 3)")
    parser.add_argument("--walls", type=int, default=4, help="Количество перегородок при генерации (по умолчанию 4)")

    sol_group = parser.add_mutually_exclusive_group()
    sol_group.add_argument("-n", "--max-solutions", type=int, default=50, help="Максимум решений для поиска (по умолчанию 50)")
    sol_group.add_argument("--all", action="store_true", help="Найти все возможные решения")

    parser.add_argument("-l", "--max-length", type=int, default=None, help="Максимальная длина связи (в клетках)")

    ui_group = parser.add_mutually_exclusive_group()
    ui_group.add_argument("--gui", action="store_true", help="Запустить в графическом режиме Pygame (по умолчанию)")
    ui_group.add_argument("--cui", action="store_true", help="Запустить в консольном режиме (CUI)")

    parser.add_argument("--non-interactive", action="store_true", help="В CUI-режиме вывести решение без ожидания ввода")
    parser.add_argument("--checkpoint", default=default_checkpoint, help="Путь к файлу сохранения состояния")
    parser.add_argument("--resume", action="store_true", help="Возобновить работу с последнего сохранённого состояния")
    parser.add_argument("--save-every", type=int, default=1000, help="Автосохранение каждые N шагов поиска")
    parser.add_argument("--step-limit", type=int, default=None, help="Остановиться через N шагов (с сохранением прогресса)")

    return parser

def save_ui_state(solver, checkpoint_path, idx):
    if checkpoint_path:
        solver.save_checkpoint(checkpoint_path, ui_state={"current_idx": idx})

def main(argv=None):
    script_dir = os.path.dirname(os.path.abspath(__file__))
    file_path = os.path.join(script_dir, 'input.txt') 
    default_checkpoint = os.path.join(script_dir, 'checkpoint.json')
    
    parser = arg_parser(file_path, default_checkpoint)
    args = parser.parse_args(argv)

    checkpoint_path = args.checkpoint
    initial_idx = 0
    
    if args.resume:
        try:
            solver, ui_state = load_checkpoint(checkpoint_path)
        except (FileNotFoundError, json.JSONDecodeError, KeyError, ValueError) as exc:
            print(f"Ошибка загрузки чекпоинта '{checkpoint_path}': {exc}")
            return 1
        
        initial_idx = ui_state.get("current_idx", 0)
        size = solver.size
        my_board = solver.board
        walls = solver.walls

        if not solver.completed:
            try:
                solutions = solver.solve(
                    checkpoint_path=checkpoint_path,
                    save_every=args.save_every,
                    step_limit=args.step_limit,
                    resume_state=True,
                )
            except KeyboardInterrupt:
                print(f"\nПоиск прерван. Прогресс сохранён в '{checkpoint_path}'. Запустите с --resume для продолжения.")
                return 130

            if solver.interrupted:
                print(f"Поиск приостановлен по лимиту шагов. Прогресс сохранён в '{checkpoint_path}'.")
                return 0
        else:
            solutions = solver.solutions

    else:
        if args.generate:
            print("Генерация карты")
            try:
                size, my_board, walls = generate_puzzle(max_x=args.max_x, 
                                                        max_y=args.max_y, 
                                                        num_pairs=args.pairs, 
                                                        num_walls=args.walls, 
                                                        max_length=args.max_length)
            except (ValueError, RuntimeError) as exc:
                print(f"Ошибка генерации: {exc}")
                return 1
            save_puzzle_to_file(args.input, size, my_board, walls)
            print(f"Новая карта успешно сохранена в {args.input}")

        size, my_board, walls = parsing_coordinates(args.input)
        if not size or not my_board:
            print("Не удалось прочесть или распарсить файл карты")
            return 1

        max_solutions = None if args.all else args.max_solutions
        solver = HexNumberlink(size, my_board, walls)

    
        try:
            solutions = solver.solve(
                max_solutions=max_solutions, 
                max_length=args.max_length,
                checkpoint_path=checkpoint_path,
                save_every=args.save_every,
                step_limit=args.step_limit,
            )
        except KeyboardInterrupt:
            print(f"\nПоиск прерван. Прогресс сохранён в '{checkpoint_path}'. Запустите с --resume для продолжения.")
            return 130
    
        if solver.interrupted:
            print(f"Поиск приостановлен по лимиту шагов. Прогресс сохранён в '{checkpoint_path}'.")
            return 0

    on_state_change = partial(save_ui_state, solver, checkpoint_path)

    if args.cui:
        if solutions:
            print(f"Найдено решений: {len(solutions)}")
        run_cui(
            size,
            my_board,
            solutions,
            solver.numbers,
            solver.pairs,
            walls,
            initial_idx=initial_idx,
            interactive=not args.non_interactive,
            on_state_change=on_state_change,
        )
    else:
        if solutions:
            print(f"Найдено решений: {len(solutions)}")
            run_gui(
                size,
                my_board,
                solutions,
                solver.numbers,
                solver.pairs,
                walls,
                initial_idx=initial_idx,
                on_state_change=on_state_change,
            )
        else:
            print("Решений не найдено")

    return 0

if __name__ == "__main__":
    sys.exit(main())