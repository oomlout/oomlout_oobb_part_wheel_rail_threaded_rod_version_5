"""Offline release check. Requires Playwright with Chromium and PyMuPDF."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
import shutil

import pymupdf
from playwright.sync_api import sync_playwright


def verify(html, pdf, *attachments):
    with TemporaryDirectory() as folder, sync_playwright() as playwright:
        isolated = Path(folder) / html.name
        shutil.copyfile(html, isolated)
        browser = playwright.chromium.launch()
        try:
            page = browser.new_page(offline=True)
            errors = []
            page.on("pageerror", lambda error: errors.append(str(error)))
            page.on("requestfailed", lambda request: errors.append(request.url))
            page.goto(isolated.as_uri())
            with pymupdf.open(pdf) as book:
                count = len(book)
            for width, height in [(1366, 768), (390, 844)]:
                page.set_viewport_size({"width": width, "height": height})
                page.goto(isolated.as_uri())
                page.wait_for_function("document.querySelector('#jump').value === 'page-01'")
                for number in range(1, count + 1):
                    if number > 1:
                        page.click("#next")
                    page.wait_for_function("id => document.querySelector('#jump').value === id",
                                           arg=f"page-{number:02d}")
                    page.locator("#page").evaluate("image => image.decode()")
                    if page.evaluate("document.body.scrollWidth > innerWidth"):
                        raise AssertionError(f"Viewport overflow on page {number} at {width}px")
                page.click("#previous")
                page.click("#zoom")
                if page.get_attribute("#zoom", "aria-pressed") != "true":
                    raise AssertionError("Zoom failed")
                page.click("#zoom")
                page.select_option("#jump", "page-01")
            buttons = page.locator("#downloads button")
            if buttons.count() != 1 + len(attachments):
                raise AssertionError("Wrong number of embedded downloads")
            for index, path in enumerate((pdf, *attachments)):
                with page.expect_download() as event:
                    buttons.nth(index).click()
                file = event.value
                if file.suggested_filename != path.name or file.path().read_bytes() != path.read_bytes():
                    raise AssertionError(f"Different download: {path}")
            page.evaluate("Promise.all([...document.images].map(image=>image.decode()))")
            with pymupdf.open(stream=page.pdf(prefer_css_page_size=True), filetype="pdf") as printed:
                if len(printed) != count or any(not p.get_images() for p in printed):
                    raise AssertionError(f"Expected {count} illustrated pages, got {len(printed)}")
            if errors:
                raise AssertionError(errors)
        finally:
            browser.close()
    print(f"Verified {count} offline pages and {1+len(attachments)} downloads for {html.name}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("html", type=Path)
    parser.add_argument("pdf", type=Path)
    parser.add_argument("attachments", nargs="*", type=Path)
    args = parser.parse_args()
    verify(args.html, args.pdf, *args.attachments)
