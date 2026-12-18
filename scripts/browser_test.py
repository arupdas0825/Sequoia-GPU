"""Exercise the local app with a new, disposable project."""

import os
import shutil
import tempfile
import time
import zipfile
from pathlib import Path

from PIL import Image
from playwright.sync_api import expect, sync_playwright

scratch = tempfile.TemporaryDirectory()
shoot = Path(scratch.name) / "shoot"
(shoot / "inside").mkdir(parents=True)
Image.new("RGB", (200, 160), "pink").save(shoot / "a.jpg")
shutil.copy(shoot / "a.jpg", shoot / "inside/copy.jpg")
Image.new("RGB", (100, 180), "blue").save(shoot / "inside/second.jpg")
(shoot / "bad.jpeg").write_bytes(b"bad")
with sync_playwright() as w:
    browser = w.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    p = browser.new_page(viewport={"width": 1320, "height": 830})
    p.set_default_timeout(30000)
    errors = []
    p.on("pageerror", lambda exc: errors.append(str(exc)))
    p.on("console", lambda msg: print(msg.text) if msg.type == "error" else None)

    def button(s):
        return p.get_by_role("button", name=s, exact=True)

    def link(s):
        return p.get_by_role("link", name=s, exact=True)

    try:
        p.goto("http://127.0.0.1:8765/")
        button("New Project").click()
        name = "Spring session " + str(int(time.time_ns()))
        p.locator("#event-name-input").fill(name)
        p.locator("button[type=submit]").click()
        button("Upload Photos").click()
        with p.expect_file_chooser() as chooser:
            button("Choose folder").click()
        chooser.value.set_files(shoot.resolve())
        p.get_by_text("Import finished").wait_for()
        print("folder", p.locator("main").inner_text())
        assert "3 stored · 1 failed" in p.locator("main").inner_text()
        button("Upload Photos").click()
        with p.expect_file_chooser() as chooser:
            button("Choose photos").click()
        chooser.value.set_files([str((shoot / "inside/second.jpg").resolve())])
        p.get_by_text("1 stored · 0 failed", exact=False).wait_for()
        link("Continue to processing →").click()
        button("Start analysis").click()
        p.get_by_text("Review ready").wait_for()
        link("Review duplicates").click()
        button("Select group").wait_for()
        p.get_by_text("1 / 2", exact=True).wait_for()

        button("Compare first two").click()
        button("Close").click()
        button("Keep suggested").click()
        with p.expect_download() as dl:
            link("Export kept (1)").click()
        assert len(zipfile.ZipFile(dl.value.path()).namelist()) == 1
        button("Select group").click()
        button("Next →").click()
        button("Select group").click()
        button("Review deletion").click()
        button("Cancel").click()
        button("Review deletion").click()
        button("Move to Trash").click()
        p.get_by_text("No matching groups").wait_for()
        link("Dashboard").click()
        button("Trash (4)").click()
        button("Restore").first.click()
        button("Trash (3)").wait_for()
        button("All").click()
        button("Switch theme").click()
        p.set_viewport_size({"width": 390, "height": 844})

        assert p.evaluate("document.documentElement.scrollWidth <= innerWidth")
        link("CUDA Benchmarks").click()
        button("Run benchmark").click()
        p.get_by_text("Average time per frame").wait_for()
        link("Projects").click()
        p.locator(".sequoia-card").filter(has_text=name).get_by_text(
            "Delete Project"
        ).click()
        p.get_by_role("dialog").get_by_text("Delete Project", exact=True).click()
        expect(p.get_by_text(name)).to_have_count(0)
        assert not errors, errors
        print("PASS")
    finally:
        print(errors, p.locator("body").inner_text()[:600])
        browser.close()
