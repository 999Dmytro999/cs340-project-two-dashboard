"""Mocked database and notebook regression tests; no server or Dash required."""
import ast
import json
import os
from pathlib import Path
import traceback
import unittest
from unittest.mock import MagicMock, patch
from zipfile import ZipFile

from pymongo.errors import PyMongoError
from CRUD_Python_Module import AnimalShelter, DatabaseError


ROOT = Path(__file__).resolve().parents[1]
ENV = {"MONGODB_USERNAME": "test-user", "MONGODB_PASSWORD": "test-secret"}


class DatabaseTests(unittest.TestCase):
    def setUp(self):
        self.env_patch = patch.dict(os.environ, ENV, clear=True)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.client_patch = patch("CRUD_Python_Module.MongoClient")
        self.factory = self.client_patch.start()
        self.addCleanup(self.client_patch.stop)
        self.client = self.factory.return_value
        self.db = AnimalShelter()
        self.collection = self.db.collection
        self.cursor = self.collection.find.return_value
        self.cursor.__enter__.return_value = self.cursor
        self.cursor.limit.return_value = self.cursor
        self.cursor.__iter__.side_effect = lambda: iter([{"breed": "Dog"}])

    def test_environment_defaults_and_ping(self):
        self.factory.assert_called_once_with(host="localhost", port=27017,
            username="test-user", password="test-secret", authSource="admin",
            serverSelectionTimeoutMS=5000, connectTimeoutMS=5000)
        self.client.__getitem__.assert_called_with("aac")
        self.db.database.__getitem__.assert_called_with("animals")
        self.client.admin.command.assert_called_once_with("ping")

    def test_environment_configuration(self):
        with patch.dict(os.environ, {"MONGODB_HOST": "db.local", "MONGODB_PORT": "27018",
            "MONGODB_DATABASE": "shelter", "MONGODB_COLLECTION": "records",
            "MONGODB_AUTH_SOURCE": "shelter"}):
            AnimalShelter()
        kwargs = self.factory.call_args.kwargs
        self.assertEqual((kwargs["host"], kwargs["port"], kwargs["authSource"]),
                         ("db.local", 27018, "shelter"))
        self.client.__getitem__.assert_called_with("shelter")
        self.db.database.__getitem__.assert_called_with("records")

    def test_explicit_settings_override_environment(self):
        AnimalShelter("explicit-user", "explicit-secret", host="override", port=27019,
                      database="other", collection="items", auth_source="other")
        self.assertEqual(self.factory.call_args.kwargs["username"], "explicit-user")
        self.assertEqual(self.factory.call_args.kwargs["host"], "override")
        self.assertEqual(self.factory.call_args.kwargs["port"], 27019)

    def test_missing_credentials_fail_before_connection(self):
        for key in ENV:
            with self.subTest(key=key), patch.dict(os.environ, {}, clear=True):
                other = {k: v for k, v in ENV.items() if k != key}
                with patch.dict(os.environ, other):
                    self.factory.reset_mock()
                    with self.assertRaisesRegex(ValueError, key):
                        AnimalShelter()
                    self.factory.assert_not_called()

    def test_blank_credentials_rejected(self):
        for key in ENV:
            with self.subTest(key=key), patch.dict(os.environ, {key: " "}):
                with self.assertRaises(ValueError):
                    AnimalShelter()

    def test_invalid_port_rejected(self):
        for value in ("secret-value", 0, 65536, True, 2.5):
            with self.subTest(value=value), self.assertRaises(ValueError) as caught:
                AnimalShelter(port=value)
            self.assertNotIn("secret-value", str(caught.exception))

    def test_invalid_host_and_empty_settings(self):
        for options in ({"host": "mongodb://user:secret@host"}, {"host": ""},
                        {"database": ""}, {"collection": ""}, {"auth_source": ""}):
            with self.subTest(options=options), self.assertRaises(ValueError):
                AnimalShelter(**options)

    def test_connection_failure_safe_and_closes_client(self):
        self.client.admin.command.side_effect = PyMongoError("test-secret")
        with self.assertLogs("CRUD_Python_Module", "ERROR") as logs:
            with self.assertRaises(DatabaseError) as caught:
                AnimalShelter()
        self.client.close.assert_called_once()
        self.assertNotIn("test-secret", "".join(logs.output))
        self.assertNotIn("test-secret", "".join(traceback.format_exception(caught.exception)))

    def test_invalid_crud_inputs_do_not_reach_database(self):
        calls = [lambda: self.db.create(None), lambda: self.db.create([]),
                 lambda: self.db.create({}), lambda: self.db.read(None),
                 lambda: self.db.read([]), lambda: self.db.update([], {"name": "x"}),
                 lambda: self.db.update({"name": "x"}, None),
                 lambda: self.db.update({"name": "x"}, []),
                 lambda: self.db.update({"name": "x"}, {}), lambda: self.db.delete(None),
                 lambda: self.db.delete([])]
        self.collection.reset_mock()
        for call in calls:
            with self.subTest(call=call), self.assertRaises(ValueError):
                call()
        self.assertEqual(self.collection.mock_calls, [])

    def test_empty_destructive_queries_blocked(self):
        with self.assertRaises(ValueError):
            self.db.update({}, {"name": "x"})
        with self.assertRaises(ValueError):
            self.db.delete({})
        for value in ("yes", 1, None):
            with self.subTest(value=value), self.assertRaises(ValueError):
                self.db.delete({}, allow_all=value)
        self.collection.update_many.assert_not_called()
        self.collection.delete_many.assert_not_called()

    def test_explicit_bulk_opt_in(self):
        self.collection.update_many.return_value.modified_count = 3
        self.collection.delete_many.return_value.deleted_count = 2
        self.assertEqual(self.db.update({}, {"name": "x"}, allow_all=True), 3)
        self.assertEqual(self.db.delete({}, allow_all=True), 2)
        self.collection.update_many.assert_called_once_with({}, {"$set": {"name": "x"}})
        self.collection.delete_many.assert_called_once_with({})

    def test_successful_crud_return_values(self):
        self.assertTrue(self.db.create({"name": "x"}))
        self.collection.insert_one.assert_called_once_with({"name": "x"})
        self.collection.update_many.return_value.modified_count = 1
        self.collection.delete_many.return_value.deleted_count = 0
        self.assertEqual(self.db.update({"name": "x"}, {"name": "y"}), 1)
        self.assertEqual(self.db.delete({"name": "missing"}), 0)

    def test_read_query_projection_limit_and_cursor_cleanup(self):
        query, projection = {"animal_type": "Dog"}, {"_id": 0}
        self.assertEqual(self.db.read(query, projection=projection, limit=100), [{"breed": "Dog"}])
        self.collection.find.assert_called_once_with(query, projection)
        self.cursor.limit.assert_called_once_with(100)
        self.cursor.__exit__.assert_called_once()

    def test_read_empty_query_and_no_limit(self):
        self.assertEqual(self.db.read({}), [{"breed": "Dog"}])
        self.collection.find.assert_called_once_with({}, None)
        self.cursor.limit.assert_not_called()

    def test_invalid_read_options(self):
        for limit in (0, -1, True, "10", 1.5):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                self.db.read({}, limit=limit)
        with self.assertRaises(ValueError):
            self.db.read({}, projection=["breed"])
        self.collection.find.assert_not_called()

    def test_index_definition_repeatable_request(self):
        self.collection.create_index.return_value = "rescue_type_sex_breed_age"
        for _ in range(2):
            self.assertEqual(self.db.ensure_indexes(), "rescue_type_sex_breed_age")
        expected = [("animal_type", 1), ("sex_upon_outcome", 1),
                    ("breed", 1), ("age_upon_outcome_in_weeks", 1)]
        self.assertEqual(self.collection.create_index.call_count, 2)
        self.collection.create_index.assert_called_with(expected, name="rescue_type_sex_breed_age")

    def test_driver_errors_consistent_and_secret_free(self):
        operations = [lambda: self.db.create({"name": "x"}), lambda: self.db.read({}),
                      lambda: self.db.update({"name": "x"}, {"name": "y"}),
                      lambda: self.db.delete({"name": "x"}), self.db.ensure_indexes]
        for method in ("insert_one", "find", "update_many", "delete_many", "create_index"):
            getattr(self.collection, method).side_effect = PyMongoError("test-secret")
        for operation in operations:
            with self.subTest(operation=operation), self.assertLogs("CRUD_Python_Module", "ERROR") as logs:
                with self.assertRaises(DatabaseError) as caught:
                    operation()
                self.assertNotIn("test-secret", "".join(logs.output))
                self.assertNotIn("test-secret", "".join(traceback.format_exception(caught.exception)))

    def test_deferred_cursor_failure_and_cleanup(self):
        self.cursor.__iter__.side_effect = PyMongoError("test-secret")
        with self.assertLogs("CRUD_Python_Module", "ERROR"):
            with self.assertRaises(DatabaseError):
                self.db.read({})
        self.cursor.__exit__.assert_called_once()


class NotebookTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.notebook = json.loads((ROOT / "ProjectTwoDashboard.ipynb").read_text())
        cls.source = "".join(cls.notebook["cells"][0]["source"])
        cls.tree = ast.parse(cls.source)
        cls.callback = next(n for n in cls.tree.body if isinstance(n, ast.FunctionDef)
                            and n.name == "update_dashboard")

    def test_rescue_queries_and_reset(self):
        # Execute the real callback body without importing Dash or starting a server.
        callback = ast.FunctionDef(name=self.callback.name, args=self.callback.args,
            body=self.callback.body, decorator_list=[])
        module = ast.fix_missing_locations(ast.Module(body=[callback], type_ignores=[]))
        db = MagicMock()
        pd = MagicMock()
        pd.DataFrame.from_records.return_value.columns = []
        namespace = {"db": db, "pd": pd}
        exec(compile(module, "notebook-callback", "exec"), namespace)
        expected = {
            "water": ("Intact Female", 26, 156, ["Labrador Retriever Mix", "Chesapeake Bay Retriever", "Newfoundland"]),
            "mountain": ("Intact Male", 26, 156, ["German Shepherd", "Alaskan Malamute", "Old English Sheepdog", "Siberian Husky", "Rottweiler"]),
            "disaster": ("Intact Male", 20, 300, ["Doberman Pinscher", "German Shepherd", "Golden Retriever", "Bloodhound", "Rottweiler"]),
        }
        for mode, (sex, low, high, breeds) in expected.items():
            with self.subTest(mode=mode):
                namespace["update_dashboard"](mode)
                db.read.assert_called_with({"animal_type": "Dog", "breed": {"$in": breeds},
                    "sex_upon_outcome": sex, "age_upon_outcome_in_weeks": {"$gte": low, "$lte": high}}, projection={"_id": 0})
        namespace["update_dashboard"]("reset")
        db.read.assert_called_with({}, projection={"_id": 0})

    def test_bounded_startup_without_automatic_full_read(self):
        reads = [n for n in ast.walk(self.tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Attribute) and n.func.attr == "read"
                 and isinstance(n.func.value, ast.Name) and n.func.value.id == "db"]
        self.assertEqual(len(reads), 2)
        initial = next(n for n in reads if any(k.arg == "limit" for k in n.keywords))
        self.assertEqual(ast.literal_eval(initial.args[0]), {})
        limit = next(k.value for k in initial.keywords if k.arg == "limit")
        self.assertEqual(limit.id, "INITIAL_LIMIT")
        self.assertIn("INITIAL_LIMIT = 100", self.source)
        self.assertTrue(any(k.arg == "prevent_initial_call" and ast.literal_eval(k.value)
                            for k in self.callback.decorator_list[0].keywords))

    def test_credentials_external_and_outputs_cleared(self):
        module = ast.parse((ROOT / "CRUD_Python_Module.py").read_text())
        constructor = next(n for n in ast.walk(module) if isinstance(n, ast.FunctionDef) and n.name == "__init__")
        self.assertTrue(all(ast.literal_eval(v) is None for v in constructor.args.defaults))
        calls = [n for n in ast.walk(self.tree) if isinstance(n, ast.Call)
                 and isinstance(n.func, ast.Name) and n.func.id == "AnimalShelter"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0].args, [])
        self.assertEqual(calls[0].keywords, [])
        for cell in self.notebook["cells"]:
            if cell["cell_type"] == "code":
                self.assertEqual(cell["outputs"], [])
                self.assertIsNone(cell["execution_count"])

    def test_original_credential_removed_including_word_xml(self):
        # Construct the old marker so the scan itself does not retain a credential.
        marker = "Temp" + "Pass" + "123"
        for path in ROOT.rglob("*"):
            if not path.is_file() or ".git" in path.parts or "__pycache__" in path.parts:
                continue
            if path.suffix == ".docx":
                with ZipFile(path) as doc:
                    for name in doc.namelist():
                        if name.endswith(".xml"):
                            self.assertNotIn(marker, doc.read(name).decode("utf-8"))
            else:
                self.assertNotIn(marker, path.read_text(encoding="utf-8"), str(path))


if __name__ == "__main__":
    unittest.main()
