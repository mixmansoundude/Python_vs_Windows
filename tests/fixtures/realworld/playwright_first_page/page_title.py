from playwright.sync_api import sync_playwright

with sync_playwright() as p:
    browser = p.chromium.launch()
    page = browser.new_page()
    page.set_content("<title>My first page</title><h1>Hello</h1>")
    print("Title:", page.title())
    browser.close()
