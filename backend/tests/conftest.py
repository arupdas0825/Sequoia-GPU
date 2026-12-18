"""Use disposable local storage before importing the FastAPI application."""

import os
import tempfile

sandbox = tempfile.TemporaryDirectory()
os.environ["SEQUOIA_DATA"] = sandbox.name
