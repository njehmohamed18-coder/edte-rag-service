"""Uses the running dashboard in a browser and saves screenshots of both views."""

import sys
from pathlib import Path

from playwright.sync_api import expect, sync_playwright

EXAMPLES = Path(__file__).resolve().parents[1] / "docs" / "examples"


def main(url: str, output: Path) -> None:
    output.mkdir(parents=True, exist_ok=True)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 800})
        page.goto(url)
        for name in ("billing_policy.md", "finance_roles.md"):
            page.locator("input[type=file]").set_input_files(EXAMPLES / name)
            expect(page.get_by_text(name).first).to_be_visible(timeout=30_000)
            page.get_by_role("button", name="Process document").click()
            expect(page.get_by_text("Stored 1 chunks")).to_be_visible(timeout=60_000)
            page.reload()
        expect(page.get_by_test_id("stDataFrame")).to_be_visible(timeout=30_000)
        page.wait_for_timeout(2000)
        page.screenshot(path=output / "knowledge-base.png")

        page.set_viewport_size({"width": 1280, "height": 1050})
        page.get_by_text("Chat", exact=True).click()
        box = page.get_by_placeholder("Ask about your policies")
        box.fill("Can interns modify invoices?")
        box.press("Enter")
        graph = page.get_by_test_id("stGraphVizChart")
        expect(graph.get_by_text("resource: invoices")).to_be_visible(timeout=60_000)
        page.wait_for_timeout(2000)
        page.screenshot(path=output / "chat.png")
        browser.close()


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
