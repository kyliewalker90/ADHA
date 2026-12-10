"""Let MTKClient import Cryptodome when Debian only ships Crypto."""

import importlib.abc
import importlib.util
import sys


class _CryptodomeLoader(importlib.abc.Loader):
    def __init__(self, mapped: str) -> None:
        self.mapped = mapped

    def create_module(self, spec):
        return importlib.import_module(self.mapped)

    def exec_module(self, module) -> None:
        return None


class _CryptodomeFinder(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path, target=None):
        if fullname != "Cryptodome" and not fullname.startswith("Cryptodome."):
            return None
        mapped = "Crypto" + fullname[len("Cryptodome") :]
        if importlib.util.find_spec(mapped) is None:
            return None
        return importlib.util.spec_from_loader(fullname, _CryptodomeLoader(mapped))


sys.meta_path.insert(0, _CryptodomeFinder())
