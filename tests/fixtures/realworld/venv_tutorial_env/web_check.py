import requests

page = requests.Request("GET", "https://example.com/search", params={"q": "python"}).prepare()
print("Ready to open", page.url)
