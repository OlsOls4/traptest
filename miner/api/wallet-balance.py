import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from _handler import make_handler  # noqa: E402

class handler(make_handler("/v1/wallet-balance")):
    pass
