from unittest.mock import MagicMock, patch
import pygame
import pytest

from cui import format_board_cui, format_solution_paths, run_cui
from generator import generate_puzzle, save_puzzle_to_file
from gui import get_color, get_hex_points, get_pixel_coordinates, run_gui
from info_parser import get_neighbours, hex_distance, parsing_coordinates
from numberlink import main
from solver import HexNumberlink, build_path_map, load_checkpoint

def test_generate_puzzle_valid_and_solvable():
    max_x, max_y, num_pairs, num_walls = 4, 4, 3, 5
    size, board, walls, paths = generate_puzzle(
        max_x, max_y, num_pairs, num_walls, max_length=6, return_solution=True
    )

    assert size == {"max_x": max_x, "max_y": max_y}
    assert len(board) == num_pairs * 2
    assert set(board.values()) == {1, 2, 3}
    assert len(paths) == num_pairs

    for path in paths.values():
        assert 2 <= len(path) <= 6

    solver = HexNumberlink(size, board, walls)
    solutions = solver.solve(max_solutions=1, max_length=6)
    assert len(solutions) == 1


def test_generate_puzzle_invalid_params():
    with pytest.raises(ValueError):
        generate_puzzle(-1, 4, 1)
    with pytest.raises(ValueError):
        generate_puzzle(1, 1, 3)  
    with pytest.raises(ValueError):
        generate_puzzle(3, 3, 1, max_length=1)


def test_save_puzzle_to_file_roundtrip(tmp_path):
    output_file = tmp_path / "generated.txt"
    size = {"max_x": 3, "max_y": 3}
    board = {(0, 0): 1, (1, 1): 1, (2, 2): 2, (3, 3): 2}
    walls = {frozenset([(0, 0), (0, 1)])}

    save_puzzle_to_file(str(output_file), size, board, walls)
    assert output_file.exists()

    parsed_size, parsed_board, parsed_walls = parsing_coordinates(str(output_file))
    assert parsed_size == size
    assert parsed_board == board
    assert parsed_walls == walls

def test_valid_parse_file(tmp_path):
    file = tmp_path / "map.txt"
    file.write_text("SIZE 4 4\n0 0 1\n3 3 1\n1 1 2\n2 2 2\n", encoding="utf-8")

    size, board, walls = parsing_coordinates(str(file))
    assert size == {"max_x": 4, "max_y": 4}
    assert board == {(0, 0): 1, (3, 3): 1, (1, 1): 2, (2, 2): 2}
    assert walls == set()


def test_valid_parse_size_with_colon_and_comments(tmp_path):
    file = tmp_path / "map.txt"
    file.write_text(
        "# Комментарий\nSIZE: 3 3\n\nWALL 0 0 0 1\n0 0 1\n1 1 1\n",
        encoding="utf-8",
    )
    size, board, walls = parsing_coordinates(str(file))
    assert size == {"max_x": 3, "max_y": 3}
    assert board == {(0, 0): 1, (1, 1): 1}
    assert walls == {frozenset([(0, 0), (0, 1)])}


@pytest.mark.parametrize(
    "content",
    [
        "SIZE 4 4\n0 0 1\n3 3 1\n1 1 1",            # нечётное количество
        "SIZE 4 4\n0 0 1\n3 3 1\n1 1 2\n0 0 2",     # дубликат координаты
        "SIZE 2 2\n3 1 1\n0 0 1",                   # выход за границы
        "SIZE 3 3\n0 0 smth\n1 1 1",                # некорректный формат строки
        "SIZE -1 3\n0 0 1\n1 1 1",                  # отрицательный размер
        "0 0 1\n1 1 1",                             # не задан SIZE
        "SIZE 3 3\n",                               # пустая доска без цифр
        "SIZE 3 3\n0 0 0\n1 1 0",                   # цифра <= 0
        "SIZE 4 4\nWALL 0 0 4 4\n0 0 1\n1 1 1",     # стена между несоседними клетками
        "SIZE 4 4\nWALL 1 1 1 1\n0 0 1\n1 1 1",     # стена самой на себя
        "SIZE 4 4\nWALL 0 0 5 0\n0 0 1\n1 1 1",     # стена за пределами поля
        "SIZE 3 3\nSIZE 4 4\n0 0 1\n1 1 1",         # дубликат SIZE
    ],
)
def test_invalid_inputs_rejected(tmp_path, content):
    file = tmp_path / "invalid.txt"
    file.write_text(content, encoding="utf-8")
    size, board, walls = parsing_coordinates(str(file))
    assert size is None
    assert board is None
    assert walls is None


def test_file_not_found(tmp_path):
    size, board, walls = parsing_coordinates(str(tmp_path / "missing.txt"))
    assert (size, board, walls) == (None, None, None)

def test_get_neighbours_variants():
    size = {"max_x": 5, "max_y": 5}

    assert set(get_neighbours(2, 2, size)) == {(3, 2), (1, 2), (2, 3), (2, 1), (1, 1), (1, 3)}
    assert set(get_neighbours(0, 0, size)) == {(1, 0), (0, 1)}
    assert set(get_neighbours(0, 2, size)) == {(1, 2), (0, 3), (0, 1)}
    assert set(get_neighbours(0, 3, size)) == {(1, 3), (0, 4), (0, 2), (1, 2), (1, 4)}
    assert get_neighbours(0, 0, {"max_x": 0, "max_y": 0}) == []


def test_hex_distance():
    assert hex_distance((0, 0), (0, 0)) == 0
    assert hex_distance((0, 0), (0, 1)) == 1
    assert hex_distance((0, 0), (1, 1)) == 2
    assert hex_distance((0, 3), (1, 4)) == 1

def test_solver_empty_and_zero_limit():
    solver = HexNumberlink({"max_x": 2, "max_y": 2}, {})
    assert solver.solve() == []

    solver_one = HexNumberlink({"max_x": 1, "max_y": 1}, {(0, 0): 1, (1, 1): 1})
    assert solver_one.solve(max_solutions=0) == []


def test_solver_all_solutions_and_limit():
    size = {"max_x": 1, "max_y": 1}
    board = {(0, 0): 1, (1, 1): 1}
    solver = HexNumberlink(size, board)

    all_solutions = solver.solve(max_solutions=None)
    assert len(all_solutions) == 4

    limited = solver.solve(max_solutions=2)
    assert len(limited) == 2


def test_solver_max_length_constraint():
    size = {"max_x": 2, "max_y": 2}
    board = {(0, 0): 1, (2, 0): 1}
    solver = HexNumberlink(size, board)

    assert solver.solve(max_solutions=None, max_length=2) == []
    solutions_len_3 = solver.solve(max_solutions=None, max_length=3)
    assert len(solutions_len_3) == 1
    assert solutions_len_3[0] == [(0, 0), (1, 0), (2, 0)]


def test_solver_walls_blocking():
    size = {"max_x": 1, "max_y": 1}
    board = {(0, 0): 1, (1, 0): 1}
    walls = {
        frozenset([(0, 0), (1, 0)]),
        frozenset([(0, 0), (0, 1)]),
    }
    solver = HexNumberlink(size, board, walls)
    assert solver.solve(max_solutions=None) == []


def test_solver_no_solutions():
    size = {"max_x": 2, "max_y": 2}
    board = {(0, 0): 1, (2, 2): 1, (1, 0): 2, (0, 1): 2}
    solver = HexNumberlink(size, board)
    assert solver.solve(max_solutions=10) == []

def test_solver_checkpoint_and_resume(tmp_path):
    size = {"max_x": 2, "max_y": 2}
    board = {(0, 0): 1, (2, 0): 1, (0, 2): 2, (2, 2): 2}
    checkpoint = tmp_path / "state.json"

    expected = HexNumberlink(size, board).solve(max_solutions=None)
    assert len(expected) > 1

    partial_solver = HexNumberlink(size, board)
    partial_solver.solve(max_solutions=None, checkpoint_path=str(checkpoint), step_limit=5)
    assert partial_solver.interrupted is True
    assert partial_solver.completed is False
    assert checkpoint.exists()

    while True:
        resumed_solver, _ = load_checkpoint(str(checkpoint))
        if resumed_solver.completed:
            break
        resumed_solver.solve(checkpoint_path=str(checkpoint), step_limit=5, resume_state=True)
        if resumed_solver.completed:
            break

    assert resumed_solver.solutions == expected


def test_solver_keyboard_interrupt_saves_checkpoint(tmp_path):
    size = {"max_x": 2, "max_y": 2}
    board = {(0, 0): 1, (2, 2): 1}
    checkpoint = tmp_path / "interrupt.json"

    solver = HexNumberlink(size, board)
    with patch("solver.get_neighbours", side_effect=KeyboardInterrupt):
        with pytest.raises(KeyboardInterrupt):
            solver.solve(max_solutions=None, checkpoint_path=str(checkpoint))

    assert solver.interrupted is True
    assert checkpoint.exists()
    loaded, _ = load_checkpoint(str(checkpoint))
    assert loaded.completed is False

def test_cui_formatting_and_non_interactive(capsys):
    size = {"max_x": 2, "max_y": 1}
    board = {(0, 0): 1, (2, 0): 1}
    walls = {frozenset([(0, 0), (0, 1)])}
    pairs = {1: [(0, 0), (2, 0)]}
    sol = [(0, 0), (1, 0), (2, 0)]

    ascii_grid = format_board_cui(size, board, walls, sol, [1], pairs)
    assert "[1]" in ascii_grid
    assert "1" in ascii_grid
    assert "\\" in ascii_grid

    paths_text = format_solution_paths(sol, [1], pairs)
    assert "(0, 0) -> (1, 0) -> (2, 0)" in paths_text

    idx = run_cui(size, board, [sol], [1], pairs, walls, interactive=False)
    assert idx == 0
    captured = capsys.readouterr().out
    assert "Решение 1 из 1" in captured


def test_cui_interactive_navigation(monkeypatch, capsys):
    size = {"max_x": 1, "max_y": 1}
    board = {(0, 0): 1, (1, 1): 1}
    pairs = {1: [(0, 0), (1, 1)]}
    sols = [[(0, 0), (1, 1)], [(0, 0), (0, 1), (1, 1)]]

    inputs = iter(["n", "p", "2", "q"])
    monkeypatch.setattr("builtins.input", lambda _: next(inputs))

    saved_indices = []
    final_idx = run_cui(
        size, board, sols, [1], pairs, interactive=True, on_state_change=saved_indices.append
    )
    assert final_idx == 1
    assert saved_indices == [0, 1, 0, 1]
    assert "Решение 2 из 2" in capsys.readouterr().out


def test_cli_generate_solve_and_resume(tmp_path, capsys):
    map_file = tmp_path / "cli_map.txt"
    ckpt_file = tmp_path / "cli_ckpt.json"

    rc = main([
        "--generate",
        "--max-x", "3",
        "--max-y", "3",
        "--pairs", "2",
        "--walls", "2",
        "--input", str(map_file),
        "--checkpoint", str(ckpt_file),
        "--cui",
        "--non-interactive",
    ])
    assert rc == 0
    assert map_file.exists()
    assert ckpt_file.exists()

    rc_resume = main([
        "--resume",
        "--checkpoint", str(ckpt_file),
        "--cui",
        "--non-interactive",
    ])
    assert rc_resume == 0
    assert "Решение" in capsys.readouterr().out


def test_cli_missing_input_and_checkpoint(tmp_path):
    rc_bad_input = main(["--input", str(tmp_path / "nope.txt"), "--cui"])
    assert rc_bad_input == 1

    rc_bad_ckpt = main(["--resume", "--checkpoint", str(tmp_path / "nope.json"), "--cui"])
    assert rc_bad_ckpt == 1

def test_gui_helpers():
    px1, py1 = get_pixel_coordinates(0, 0)
    px2, py2 = get_pixel_coordinates(0, 1)
    assert px1 != px2
    assert py2 > py1

    pts = get_hex_points((px1, py1))
    assert len(pts) == 6

    assert len(get_color(12)) == 3

    numbers = [1, 2]
    pairs = {1: [(0, 0), (0, 2)], 2: [(1, 0), (1, 1)]}
    path_map = build_path_map([(0, 0), (0, 1), (0, 2), (1, 0), (1, 1)], numbers, pairs)
    assert path_map == {(0, 0): 1, (0, 1): 1, (0, 2): 1, (1, 0): 2, (1, 1): 2}


@patch("gui.pygame.display.flip")
@patch("gui.pygame.draw.lines")
@patch("gui.pygame.draw.polygon")
@patch("gui.pygame.draw.line")
@patch("gui.pygame.display.set_mode")
@patch("gui.pygame.event.get")
def test_run_gui_navigation_and_quit(
    mock_event_get, mock_set_mode, mock_line, mock_polygon, mock_lines, mock_flip
):
    size = {"max_x": 2, "max_y": 2}
    board_setup = {(0, 0): 1, (1, 1): 1}
    found_solutions = [[(0, 0), (0, 1), (1, 1)], [(0, 0), (1, 0), (1, 1)]]
    numbers = [1]
    pairs = {1: [(0, 0), (1, 1)]}
    walls = {frozenset([(0, 0), (0, 1)])}

    mock_event_get.side_effect = [
        [MagicMock(type=pygame.KEYDOWN, key=pygame.K_RIGHT)],
        [MagicMock(type=pygame.QUIT)],
    ]

    recorded = []
    idx = run_gui(
        size, board_setup, found_solutions, numbers, pairs, walls, on_state_change=recorded.append
    )

    mock_set_mode.assert_called_once()
    assert idx == 1
    assert recorded == [1, 1]


@patch("gui.pygame.display.flip")
@patch("gui.pygame.draw.polygon")
@patch("gui.pygame.display.set_mode")
@patch("gui.pygame.event.get")
def test_run_gui_no_solutions_safe(mock_event_get, mock_set_mode, mock_polygon, mock_flip):
    mock_event_get.side_effect = [[MagicMock(type=pygame.KEYDOWN, key=pygame.K_ESCAPE)]]
    idx = run_gui({"max_x": 1, "max_y": 1}, {(0, 0): 1, (1, 1): 1}, [], [1], {1: [(0, 0), (1, 1)]})
    assert idx == 0