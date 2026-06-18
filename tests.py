import os
import unittest 
import pygame
from unittest.mock import patch, MagicMock
from info_parser import parsing_coordinates, get_neighbours
from solver import HexNumberlink
from main import main, run_gui
from gui import get_pixel_coordinates, build_path_map
from generator import generate_puzzle, save_puzzle_to_file

class TestGenerator(unittest.TestCase):
    def setUp(self):
        self.test_output_file = "temp_generated_input.txt"

    def tearDown(self):
        if os.path.exists(self.test_output_file):
            os.remove(self.test_output_file)

    def test_generate_puzzle_file(self):
        max_x, max_y, num_pairs, num_walls = 4, 4, 3, 5
        size, board, walls = generate_puzzle(max_x, max_y, num_pairs, num_walls)

        self.assertEqual(size["max_x"], max_x)
        self.assertEqual(size["max_y"], max_y)

        self.assertTrue(len(board) <= num_pairs * 2)
        
        for num in board.values():
            self.assertTrue(1 <= num <= num_pairs)

        self.assertIsInstance(walls, set)
        for wall in walls:
            self.assertIsInstance(wall, frozenset)
            self.assertEqual(len(wall), 2)

    def test_save_puzzle_to_file(self):
        size = {"max_x": 3, "max_y": 3}
        board = {(0, 0): 1, (1, 1): 1, (2, 2): 2, (3, 3): 2}
        walls = {frozenset([(0, 0), (0, 1)])}

        save_puzzle_to_file(self.test_output_file, size, board, walls)

        self.assertTrue(os.path.exists(self.test_output_file))

        with open(self.test_output_file, 'r', encoding='utf-8') as f:
            content = f.read()
            
        self.assertIn("SIZE: 3 3", content)
        self.assertIn("0 0 1", content)
        
        has_wall = ("WALL 0 0 0 1" in content) or ("WALL 0 1 0 0" in content)
        self.assertTrue(has_wall, f"В файле не найдена запись стены (0,0)-(0,1). Содержимое:\n{content}")

class TestParsingCoordinatesRealFiles(unittest.TestCase):
    def setUp(self):
        self.filename = "temp_file.txt"

    def writeTempFile(self, info):
        with open(self.filename, 'w', encoding="utf-8") as file:
            file.write(info)
    
    def test_valid_parse_file(self):
        self.writeTempFile("SIZE 4 4\n0 0 1\n3 3 1\n1 1 2\n2 2 2")
        size, board, walls = parsing_coordinates(self.filename)

        self.assertEqual(size, {"max_x": 4, "max_y": 4})
        self.assertEqual(board[(0, 0)], 1)
        self.assertEqual(board[(3, 3)], 1)
        self.assertEqual(board[(1, 1)], 2)
        self.assertEqual(board[(2, 2)], 2)
        self.assertEqual(len(walls), 0)  

    def test_parse_walls(self):
        self.writeTempFile("SIZE 4 4\nWALL 1 1 1 2\n0 0 1\n3 3 1")
        size, board, walls = parsing_coordinates(self.filename)

        self.assertEqual(size, {"max_x": 4, "max_y": 4})
        self.assertIn(frozenset([(1, 1), (1, 2)]), walls)
        self.assertEqual(len(walls), 1)

    def test_invalid_count(self):
        self.writeTempFile("SIZE 4 4\n0 0 1\n3 3 1\n1 1 1")
        size, board, walls = parsing_coordinates(self.filename)
        
        self.assertIsNone(size)
        self.assertIsNone(board)
        self.assertIsNone(walls)

    def test_duplicate_coordinates(self):
        self.writeTempFile("SIZE 4 4\n0 0 1\n3 3 1\n 1 1 2\n0 0 2")
        size, board, walls = parsing_coordinates(self.filename)
        
        self.assertIsNone(size)
        self.assertIsNone(board)
        self.assertIsNone(walls)

    def test_out_of_bound(self):
        self.writeTempFile("SIZE 2 2\n3 1 1\n0 0 1")
        size, board, walls = parsing_coordinates(self.filename)
        
        self.assertIsNone(size)
        self.assertIsNone(board)
        self.assertIsNone(walls)

    def test_comments(self):
        self.writeTempFile("SIZE 3 3\n#Рандомный коммент\n\n1 1 1\n0 0 1")
        size, board, walls = parsing_coordinates(self.filename)

        self.assertEqual(size, {"max_x": 3, "max_y": 3})
        self.assertEqual(board[(1,1)], 1)
        self.assertEqual(board[(0,0)], 1)

    def test_invalid_string_format(self):
        self.writeTempFile("SIZE 3 3\n0 0 smth \n1 1 1")
        size, board, walls = parsing_coordinates(self.filename)

        self.assertIsNone(size)
        self.assertIsNone(board)
        self.assertIsNone(walls)

class TestGetNeighbours(unittest.TestCase):
    def setUp(self):
        self.size = {"max_x": 5, "max_y": 5}

    def test_central_hex_neighbours(self):
        neighbours = get_neighbours(2, 2, self.size)
        expected = [(3, 2), (1, 2), (2, 3), (2, 1), (1, 1), (1, 3)]
        
        self.assertEqual(set(neighbours), set(expected))
        self.assertEqual(len(neighbours), 6)

    def test_corner_hex_neighnours(self):
        neighbours = get_neighbours(0, 0, self.size)
        expected = [(1, 0), (0, 1)]

        self.assertEqual(set(neighbours), set(expected))
        self.assertEqual(len(neighbours), 2)

    def test_boarder_even_hex_neighbours(self):
        neighbours = get_neighbours(0, 2, self.size)
        expected = [(1, 2), (0, 3), (0, 1)]
        
        self.assertEqual(set(neighbours), set(expected))
        self.assertEqual(len(neighbours), 3)

    def test_boarder_odd_hex_neighbours(self):
        neighbours = get_neighbours(0, 3, self.size)
        expected = [(1, 3), (0, 4), (0, 2), (1, 2), (1, 4)]
        
        self.assertEqual(set(neighbours), set(expected))
        self.assertEqual(len(neighbours), 5)

class TestSolutions(unittest.TestCase):
    def test_empty_board(self):
        size = {"max_x": 2, "max_y": 2}
        board = {}  # Вообще нет цифр
        
        solver = HexNumberlink(size, board)
        solutions = solver.solve()
        self.assertEqual(len(solutions), 0)

    def test_next_start_already_visited(self):
        size = {"max_x": 2, "max_y": 1}
        board = {
            (0, 0): 1, (1, 0): 1,  # Пара 1 стоит вплотную
            (0, 1): 2, (2, 0): 2   # Старт пары 2 на пути потенциального обхода (0,1)
        }
        walls = {frozenset([(0, 0), (1, 0)])}

        solver = HexNumberlink(size, board)
        solutions = solver.solve(max_solutions=10)
        self.assertIsInstance(solutions, list)

    def test_immediate_max_solutions_limit(self):
        size = {"max_x": 1, "max_y": 1}
        board = {
            (0, 0): 1,
            (1, 1): 1
        }
        solver = HexNumberlink(size, board)
        solutions = solver.solve(max_solutions=0)
        self.assertEqual(len(solutions), 0)

    def test_one_path(self):
        size = {"max_x": 1, "max_y": 1}

        board = {
            (0, 0): 1,
            (1, 1): 1
        } 

        solver = HexNumberlink(size, board)
        solutions = solver.solve(max_solutions=10)
        self.assertEqual(len(solutions), 4)

    def test_no_solutions(self):
        size = {"max_x": 2, "max_y": 2}
        board = {
            (0, 0): 1,  
            (2, 2): 1,  
            (1, 0): 2,  
            (0, 1): 2,  
        }
        
        solver = HexNumberlink(size, board)
        solutions = solver.solve(max_solutions=10)
        self.assertEqual(len(solutions), 0)
    
    def test_max_solutions_limit(self):
        size = {"max_x": 1, "max_y": 1}

        board = {
            (0, 0): 1,
            (1, 1): 1
        } 

        solver = HexNumberlink(size, board)
        solutions = solver.solve(max_solutions=2)
        self.assertEqual(len(solutions), 2)

class TestMain(unittest.TestCase):
    def setUp(self):
        self.filename = "input.txt"
        self.backup_filename = "input.txt.bak"
        
        if os.path.exists(self.filename):
            os.rename(self.filename, self.backup_filename)

    def tearDown(self):
        if os.path.exists(self.filename):
            os.remove(self.filename)
            
        if os.path.exists(self.backup_filename):
            os.rename(self.backup_filename, self.filename)

    def writeTempFile(self, info):
        with open(self.filename, 'w', encoding="utf-8") as file:
            file.write(info)

    @patch('main.save_puzzle_to_file')
    @patch('main.generate_puzzle')
    def test_no_file(self, mock_generate, mock_save):
        mock_generate.return_value = ({"max_x": 4, "max_y": 4}, {}, set())
        
        if os.path.exists(self.filename):
            os.remove(self.filename)
            
        try:
            main() 
        except Exception as exception:
            self.fail(f'main() упал: {exception}')

    @patch('main.save_puzzle_to_file')
    @patch('main.generate_puzzle')
    @patch('main.run_gui')  
    def test_valid_main_run(self, mock_run_gui, mock_generate, mock_save):
        mock_generate.return_value = ({"max_x": 4, "max_y": 4}, {}, set())
        
        self.writeTempFile("SIZE 2 2\n0 0 1\n1 1 1")
        try:
            main()
            mock_run_gui.assert_called_once()
        except Exception as exception:
            self.fail(f"main() упал на корректных данных: {exception}")

class TestGUI(unittest.TestCase):

    def test_get_pixel_coordinates(self):
        px1, py1 = get_pixel_coordinates(0, 0)
        px2, py2 = get_pixel_coordinates(0, 1)
        
        self.assertNotEqual(px1, px2, "Для нечетных строк должно быть смещение по X")
        self.assertTrue(py2 > py1, "Координата Y для y=1 должна быть больше, чем для y=0")

    def test_build_path_map(self):
        numbers = [1, 2]
        pairs = {
            1: [(0, 0), (0, 2)],
            2: [(1, 0), (1, 1)]
        }
        solution_path = [(0, 0), (0, 1), (0, 2), (1, 0), (1, 1)]
        
        path_map = build_path_map(solution_path, numbers, pairs)
        
        self.assertEqual(path_map[(0, 0)], 1)
        self.assertEqual(path_map[(0, 1)], 1)
        self.assertEqual(path_map[(0, 2)], 1)
        self.assertEqual(path_map[(1, 0)], 2)
        self.assertEqual(path_map[(1, 1)], 2)

    @patch('gui.pygame.display.flip')          
    @patch('gui.pygame.draw.lines')            
    @patch('gui.pygame.draw.polygon')
    @patch('gui.pygame.draw.line')          
    @patch('gui.pygame.display.set_mode')
    @patch('gui.pygame.event.get')
    @patch('gui.sys.exit')
    def test_run_gui_cycles_and_quit(self, mock_sys_exit, mock_event_get, mock_set_mode, 
                                     mock_line, mock_polygon, mock_lines, mock_flip):
        size = {"max_x": 2, "max_y": 2}
        board_setup = {(0, 0): 1, (1, 1): 1}
        found_solutions = [[(0, 0), (0, 1), (1, 1)]]
        numbers = [1]
        pairs = {1: [(0, 0), (1, 1)]}
        walls = {frozenset([(0, 0), (0, 1)])}

        mock_event_get.side_effect = [
            [MagicMock(type=pygame.QUIT)],
        ]

        run_gui(size, board_setup, found_solutions, numbers, pairs, walls)

        mock_set_mode.assert_called_once()
        mock_sys_exit.assert_called_once()
        
if __name__ == "__main__":
    unittest.main()