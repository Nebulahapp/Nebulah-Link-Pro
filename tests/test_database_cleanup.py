"""Assert closure directly: Linux allows unlinking open DBs, Windows does not."""
import gc
import sqlite3
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'bridge'))
from database import open_database
from companion import Workspace
from game_paths import GamePaths
from repositories import Repositories
from game_data import write_game_data

class DatabaseCleanup(unittest.TestCase):
    def test_commit_rollback_and_close_without_garbage_collection(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'db.sqlite3'
            with open_database(path) as connection:
                connection.execute('CREATE TABLE evidence (value TEXT)')
                connection.execute("INSERT INTO evidence VALUES ('keep')")
            with self.assertRaises(sqlite3.ProgrammingError):connection.execute('SELECT 1')
            with self.assertRaisesRegex(RuntimeError,'fixture'):
                with open_database(path) as failed:
                    failed.execute("INSERT INTO evidence VALUES ('rollback')")
                    raise RuntimeError('fixture')
            with self.assertRaises(sqlite3.ProgrammingError):failed.execute('SELECT 1')
            with open_database(path) as check:
                self.assertEqual([r[0] for r in check.execute('SELECT value FROM evidence')],['keep'])
    def test_all_store_and_export_connections_close_even_when_references_retained(self):
        actual=sqlite3.connect;connections=[]
        def tracked(*args,**kwargs):
            result=actual(*args,**kwargs);connections.append(result);return result
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            with patch('database.sqlite3.connect',side_effect=tracked):
                workspace=Workspace(root/'companion.sqlite3');workspace.profiles()
                paths=GamePaths(root/'games.sqlite3');paths.list('fixture')
                repos=Repositories(root/'repos.sqlite3');repos.list()
                write_game_data(root)
            self.assertGreater(len(connections),5)
            for connection in connections:
                with self.assertRaises(sqlite3.ProgrammingError):connection.execute('SELECT 1')
            # Retain every reference while deleting, exposing Windows handle leaks.
            for path in root.iterdir():path.unlink()
    def test_export_exception_still_closes_database(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/'companion.sqlite3';Workspace(path)
            with open_database(path) as db:db.execute("INSERT INTO titles VALUES ('bad','not-json',0)")
            actual=sqlite3.connect;connections=[]
            def tracked(*args,**kwargs):
                result=actual(*args,**kwargs);connections.append(result);return result
            with patch('database.sqlite3.connect',side_effect=tracked),self.assertRaises(ValueError):write_game_data(folder)
            for connection in connections:
                with self.assertRaises(sqlite3.ProgrammingError):connection.execute('SELECT 1')

