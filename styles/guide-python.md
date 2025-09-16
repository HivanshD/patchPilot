# Python Style Notes
- Prefer meaningful names; avoid single-letter vars except in short scopes.
- Keep functions < 50 lines when possible; refactor long ones.
- Add docstrings for public functions and classes.
- Use f-strings not `%` or `format()`.
- Handle exceptions narrowly; avoid bare `except:`.
- Log with `logging` (not prints) in libraries.
- Type hints on new/modified functions.
