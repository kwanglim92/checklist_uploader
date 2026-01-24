import unittest
from unittest.mock import MagicMock, patch
import pandas as pd
from datetime import datetime
from utils.excel_parser import ChecklistExcelParser

class TestChecklistExcelParser(unittest.TestCase):
    def setUp(self):
        self.mock_filepath = "dummy.xlsx"

    @patch('utils.excel_parser.Path.exists')
    @patch('pandas.read_excel')
    def test_parse_equipment_info(self, mock_read_excel, mock_exists):
        # Setup mocks
        mock_exists.return_value = True
        
        # Mock 'Last' sheet data
        # Creating a DataFrame that mimics the structure expected by parse_equipment_info
        # It needs enough rows and columns. 
        # The parser accesses up to row 39, col 11.
        data = [['' for _ in range(20)] for _ in range(50)]
        
        # Set specific values expected by the parser
        # checklist_version at (row, col) - searching first 5 rows, 15 cols
        data[0][0] = "Industrial Check List v3.21.1"
        
        # Fixed positions
        data[21][11] = "TestModel"      # model
        data[24][11] = "SID12345"       # sid
        data[30][11] = "2023-10-27"     # end_date
        data[33][11] = "UserA"          # end_user
        data[36][11] = "EngB"           # production_engineer
        data[39][11] = "EngC"           # qc_engineer
        
        df_last = pd.DataFrame(data)
        mock_read_excel.return_value = df_last
        
        # Execute
        parser = ChecklistExcelParser(self.mock_filepath)
        info = parser.parse_equipment_info()
        
        # Verify
        self.assertEqual(info['checklist_version'], "3.21.1")
        self.assertEqual(info['model'], "TestModel")
        self.assertEqual(info['sid'], "SID12345")
        self.assertEqual(info['end_date'], "2023-10-27")
        self.assertEqual(info['end_user'], "UserA")
        self.assertEqual(info['production_engineer'], "EngB")
        self.assertEqual(info['qc_engineer'], "EngC")

    @patch('utils.excel_parser.Path.exists')
    @patch('pandas.ExcelFile')
    @patch('pandas.read_excel')
    def test_parse_measurement_data(self, mock_read_excel, mock_excel_file, mock_exists):
        # Setup mocks
        mock_exists.return_value = True
        
        # Mock ExcelFile to return sheet names
        mock_file_instance = MagicMock()
        mock_file_instance.sheet_names = ['Last', 'TestModel']
        mock_excel_file.return_value = mock_file_instance
        
        # Mock measurement data
        # Needs 'Measurement' column to filter
        data = {
            'Module': ['Mod1', 'Mod2'],
            'Check Items': ['Item1', 'Item2'],
            'Measurement': [10.5, 20.0],
            'Trend': ['Yes', None],
            'PASS/FAIL': ['Pass', 'Fail']
        }
        df_data = pd.DataFrame(data)
        mock_read_excel.return_value = df_data
        
        # Execute
        parser = ChecklistExcelParser(self.mock_filepath)
        df_result = parser.parse_measurement_data('TestModel')
        
        # Verify
        self.assertFalse(df_result.empty)
        self.assertEqual(len(df_result), 2)
        self.assertEqual(df_result.iloc[0]['Module'], 'Mod1')
        
    @patch('utils.excel_parser.Path.exists')
    def test_file_not_found(self, mock_exists):
        mock_exists.return_value = False
        with self.assertRaises(FileNotFoundError):
            ChecklistExcelParser("non_existent.xlsx")

if __name__ == '__main__':
    unittest.main()
