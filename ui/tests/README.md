GUI unit tests.

We use pytest [0] to pytest-qt [1] to test GUI code.

Install `pytest` and `pytest-qt` into the Python environment containing the GUI
dependencies. From the `ui/` directory, run:

```sh
QT_QPA_PLATFORM=offscreen PYTEST_QT_API=pyqt6 PYTHONPATH=. python -m pytest tests -v
```

Settings and autostart files use a temporary directory. Preferences tests reset
their settings before each case, and network-address tests use fixed interface
addresses, so they do not depend on the user's configuration or network access.

TODO:
 - test service class (Service.py)
 - test events window (stats.py):
   - The size of the window must be saved on close, and restored when opening it again.
   - Columns width of every view must be saved and restored properly.
   - On the Events tab, clicking on the Node, Process or Rule column must jump to the detailed view of the selected item.
   - When entering into a detail view:
     - the results limit configured must be respected (that little button on the bottom right of every tab).
     - must apply the proper SQL query for every detailed view.
   - When going back from a detail view:
     - The SQL query must be restored.
   - Test rules context menu actions.
   - Test select rows and copy them to the clipboard (ctrl+c).


0. https://docs.pytest.org/en/6.2.x/
1. https://pytest-qt.readthedocs.io/en/latest/intro.html
