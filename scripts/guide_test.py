"""Check the public guide while serving website/ at http://127.0.0.1:8097/."""

import json
import os
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.getenv("CHROMIUM"))
    p = b.new_page(
        viewport={"width": 1440, "height": 900},
        reduced_motion="reduce",
        permissions=["clipboard-read", "clipboard-write"],
    )
    p.set_default_timeout(15000)
    errors = []
    p.on("pageerror", lambda e: errors.append(e))
    p.on("response", lambda r: errors.append(r.url) if r.status >= 400 else None)
    csp = json.loads(Path("website/vercel.json").read_text())["headers"][0]["headers"][
        2
    ]["value"]

    def with_headers(route):
        response = route.fetch()
        route.fulfill(
            response=response,
            headers={**response.headers, "content-security-policy": csp},
        )

    p.route("http://127.0.0.1:8097/", with_headers)
    p.goto("http://127.0.0.1:8097/")
    p.evaluate("document.fonts.ready")
    assert len(p.locator('a[href^="#"]').all()) > 7
    assert p.evaluate(
        """[...document.querySelectorAll('a[href^="#"]')].every(e=>document.querySelector(e.hash))"""
    )
    for loc in p.locator("a[download]").all():
        with p.expect_download() as r:
            loc.click()
        dl = r.value
        assert (
            dl.path().read_bytes()
            == (Path("website/downloads") / dl.suggested_filename).read_bytes()
        )
    for i, loc in enumerate(p.locator(".thumbs button").all(), 1):
        loc.click()
        expect(p.locator("#current")).to_have_text(f"0{i}")
        assert loc.get_attribute("aria-pressed") == "true"
    p.locator("#next").click()
    expect(p.locator("#current")).to_have_text("01")
    for button in p.locator(".step button").all():
        button.click()
        p.locator("#zoom").click()
        p.locator("dialog img").evaluate("el=>el.decode()")
        assert button.get_attribute("data-name") + ".jpg" in p.locator(
            "dialog img"
        ).get_attribute("src")
        p.keyboard.press("Escape")
    for s in p.locator("summary").all():
        s.click()
    for plat in ["win", "unix"]:
        p.locator("[data-platform=" + plat + "]").click()
        for snippet in p.locator(".snippet").all():
            snippet.locator("button").click()
            expect(p.locator("#toast")).to_have_text("Copied")
            assert (
                p.evaluate("navigator.clipboard.readText()")
                == snippet.locator("code").text_content()
            )
            p.evaluate("document.getElementById('toast').textContent=''")
    for lang in ["en", "bn"]:
        if lang == "bn":
            p.locator("#lang").click()
            p.reload()
            assert p.locator("html").get_attribute("lang") == "bn"
        for width in [
            320,
            360,
            393,
            425,
            600,
            720,
            721,
            768,
            820,
            940,
            941,
            1024,
            1101,
            1280,
            1440,
            1920,
        ]:
            p.set_viewport_size({"width": width, "height": 820})
            p.evaluate("document.fonts.ready")
            overflow = p.evaluate("document.documentElement.scrollWidth-innerWidth")
            if overflow:
                errors.append([lang, width, overflow])
            if width <= 940:
                p.locator("#menu").click()
                assert p.locator("nav").is_visible()
                p.locator('nav a[href="#workflow"]').click()
                assert not p.locator("nav").is_visible()
            else:
                assert p.locator("nav").is_visible()
                assert p.locator("nav").bounding_box()["height"] < 49
            assert (
                p.locator(".gallery").bounding_box()["x"]
                + p.locator(".gallery").bounding_box()["width"]
                <= width
            )
        print(lang, "checked")
    print(errors)
    assert not errors
    b.close()
