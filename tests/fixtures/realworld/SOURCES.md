# Real-world programs: where each one comes from

CLAUDE.md Item 136. `tests/selfapps_realworld_programs.ps1` (contract-uv lane) copies each folder below, one at a time,
next to a copy of `run_setup.bat` and runs the bootstrapper the way a beginner would. Nothing is downloaded at CI time:
the files are vendored here, pinned to the commit they were taken from. The first eight came with PR #566; the second eight (from
`web_scraper_bs4` down) were added on 2026-12-20; `qrcode_shadow_from` was added on 2026-12-23 from the review of
the name-clash hint (PR #581).

Two kinds of program:

- **copied**: real code from a public repository, unchanged except where "Changes" says so. The license of each source
  repository is in `licenses/` (the license text of the repository the files came from, as its terms require).
- **written in style**: code written for this repository by the maintainer's agent in the style of forum posts and
  classroom code, because forum posts with clear licenses were out of reach when the set was chosen. Same license as this
  repository.

The folders hold only the program's own files, so the folder a test copies is exactly what a person would have.
This file, `licenses/` and `.gitattributes` sit outside the program folders and are never copied.

| Folder | Kind | Source | Commit | License | Changes | What it exercises |
|---|---|---|---|---|---|---|
| `pyjokes_repo` | copied | https://github.com/pyjokes/pyjokes (whole repository, as a ZIP download would hold it) | `f6d820b2b2e63b9f8df0da006ffb70e4e4ecbd50` | BSD-3-Clause (`licenses/pyjokes-BSD-3-Clause.txt`, also `LICENCE.txt` in the folder); the joke lists `pyjokes/jokes_en.py`, `jokes_fr.py`, `jokes_it.py` and `jokes_pl.py` carry their own CC BY-SA 3.0 notices (jokes from Stack Overflow and ICNDB, a Polish translation), kept unchanged in each file | removed `.github/` and `docs/` (CI settings and two pictures, not part of the program) | `pyproject.toml` with no dependencies and console scripts, a package with relative imports, no top-level script and no `__main__.py`, UTF-8 sources with accented letters, a `tests/` folder that imports pytest |
| `xml_to_json` | copied | https://github.com/Python-World/python-mini-projects `projects/Convert_XML_To_JSON` | `e0cfd4b0fe5e0bb4d443daba594e83332d5fb720` | MIT (`licenses/python-mini-projects-MIT.txt`) | none (the scenario deletes the shipped `output.json` from its scratch copy before the run) | `requirements.txt` with an old pin (`xmltodict==0.12.0`), reads `input.xml` next to it by a relative path, writes `output.json` and prints nothing |
| `ascii_art_opencv` | copied | same repository, `projects/Ascii_art` | `e0cfd4b0fe5e0bb4d443daba594e83332d5fb720` | MIT (`licenses/python-mini-projects-MIT.txt`) | none | `requirements.txt` pinning `opencv-python==4.3.0.36` and `numpy==1.19.1` (no wheels for any current Python), an image next to the script read by a relative path |
| `cli_todo_click` | copied | same repository, `projects/Cli_todo` | `e0cfd4b0fe5e0bb4d443daba594e83332d5fb720` | MIT (`licenses/python-mini-projects-MIT.txt`) | none | a click command group (`click==7.1.2`), a data file `todo.txt`, a UTF-8 bullet character in the source; with no arguments it prints its help |
| `guessing_game_input` | copied | https://github.com/geekcomputers/Python `Guessing_Game.py` | `ee2d9142bd9e14c45ab0d3fdcd222b48ff4f9c87` | MIT (`licenses/geekcomputers-Python-MIT.txt`) | none | a beginner game driven by `input()`; the scenario types the answers through standard input |
| `random_digit_spaces` | copied | same repository, `Generate a random number between 0 to 9.py` | `ee2d9142bd9e14c45ab0d3fdcd222b48ff4f9c87` | MIT (`licenses/geekcomputers-Python-MIT.txt`) | none | a one-line script whose file name has spaces in it |
| `progress_bar_unicode` | written in style | forum-style code (a text progress bar of the kind passed around on Q&A sites) | n/a | this repository's license | n/a | `from time import *`, block characters and a check mark printed to standard output, UTF-8 source without a coding line |
| `notepad_ansi` | written in style | classroom-style code saved by Windows Notepad in the ANSI code page | n/a | this repository's license | stored as `moyenne.py.cp1252` (bytes exactly as Notepad saves them, CRLF) so that tools which compile every `.py` in the repository skip it; the scenario renames it to `moyenne.py` | a source file in cp1252 with accented letters and no coding line, which Python 3 reads as UTF-8 |
| `web_scraper_bs4` | copied | https://github.com/realpython/materials `web-scraping-bs4` (Real Python's Beautiful Soup tutorial) | `1746e07c71947fa83656a0929bbf3d60cc4a1151` | MIT (`licenses/realpython-materials-MIT.txt`) | none | `requirements.txt` with exact pins (requests, beautifulsoup4 and their dependencies), the import name `bs4` differs from the package name, the program downloads a page from the tutorial's practice site and prints the Python jobs it finds |
| `site_checker_pkg` | copied | same repository, `python-site-connectivity-checker/source_code_final` | `1746e07c71947fa83656a0929bbf3d60cc4a1151` | MIT (`licenses/realpython-materials-MIT.txt`) | none | no top-level script: a package `rpchecker/` with `__main__.py` (run as `python -m rpchecker`) and absolute imports of itself, argparse options it needs to do anything (with none it prints `Error: no URLs to check` and exits 1), `requirements.txt` pinning `aiohttp==3.7.4.post0` (no wheels for any current Python), emoji in its output |
| `gradebook_pandas` | copied | same repository, `pandas-gradebook-project` | `1746e07c71947fa83656a0929bbf3d60cc4a1151` | MIT (`licenses/realpython-materials-MIT.txt`) | none | six numbered scripts whose names start with a digit and contain dashes (`06-final-gradebook.py` is the finished one), data files in a `data/` subfolder found through `Path(__file__).parent`, a second `requirements.txt` with old pins in that subfolder, pandas, numpy, scipy and matplotlib, `plt.show()` after printing |
| `png_to_ico_pillow` | copied | https://github.com/Python-World/python-mini-projects `projects/convert_png_images_to_ico_format` | `e0cfd4b0fe5e0bb4d443daba594e83332d5fb720` | MIT (`licenses/python-mini-projects-MIT.txt`) | none (the scenario deletes the shipped `output.ico` from its scratch copy before the run) | two scripts in one folder (`convert.py` converts `input.png`, `convertUI.py` is a tkinter window), `requirements.txt` pinning `Pillow==7.2.0` (no wheels for any current Python), the import name `PIL` differs from the package name |
| `turtle_star` | copied | https://github.com/geekcomputers/Python `Turtle_Star.py` | `ee2d9142bd9e14c45ab0d3fdcd222b48ff4f9c87` | MIT (`licenses/geekcomputers-Python-MIT.txt`) | none | a beginner turtle drawing: a window, no console output, and `turtle.done()` keeps it open until it is closed |
| `qrcode_shadow` | copied | same repository, `qrcode.py` | `ee2d9142bd9e14c45ab0d3fdcd222b48ff4f9c87` | MIT (`licenses/geekcomputers-Python-MIT.txt`) | none | a script named `qrcode.py` that does `import qrcode`, so it imports itself instead of the package; also imports `cv2` and reads its text with `input()` |
| `qrcode_shadow_from` | written in style | a beginner script saved under the name of the package it uses | n/a | this repository's license | n/a | a script named `qrcode.py` that does `from qrcode import QRCode`, for which the EXE prints a different circular-import error than for `import qrcode` |
| `internet_check_compat` | copied | same repository, `check_internet_con.py` | `ee2d9142bd9e14c45ab0d3fdcd222b48ff4f9c87` | MIT (`licenses/geekcomputers-Python-MIT.txt`) | none | standard library only, with a Python 2 fallback `from urllib2 import ...` inside `except ImportError` (a module that is not on PyPI), an optional command-line argument, a network check of google.com |
| `local_module_names` | written in style | beginner code split into files the way tutorials suggest | n/a | this repository's license | n/a | `main.py` imports its own `config.py` and `utils.py`, names that are also packages on PyPI; standard library only |

## Adding a program

1. Take code only under a license that allows copying it here (MIT, BSD, Apache-2.0, public domain; CC BY-SA forum
   posts with the attribution their terms ask for). Pin the commit or the post and add a row above.
2. Copy the license text of the source into `licenses/` if it is not there yet.
3. Add the folder name to `PROGRAMS` in `tests/test_realworld_fixtures.py`, a call and a row in
   `tests/selfapps_realworld_programs.ps1`, and the row id to `docs/agent-ndjson.md`.
