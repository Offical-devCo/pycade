# Pycade

Terminal arcade games: Snake, Pong, Tic-Tac-Toe, Hangman and Pixel Bowl (football). Uses only Python's built-in curses library.

Works on Windows, macOS, Linux, Solaris and Android (Termux). On Windows the `windows-curses` package installs automatically.

## Install and play

    pip install pycade-game
    pycade

Or install straight from this repository:

    pip install git+https://github.com/Offical-devCo/pycade.git

You can also run the single file `pycade.py` with `python3 pycade.py`.

## Controls

Arrow keys or WASD move, number keys play Tic-Tac-Toe and throw in Pixel Bowl, and `q` goes back (`Esc` in Hangman).

## Publishing a new version

1. Add 1 to the version in `pyproject.toml` and `src/pycade/__init__.py`.
2. Commit and push.
3. On GitHub, open Releases, draft a new release with a new tag such as `v1.1.1`, and publish it. The workflow in `.github/workflows/publish.yml` builds the package and uploads it to PyPI.
