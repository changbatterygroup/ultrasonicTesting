"""Import all Python modules in this package."""

import importlib
import pkgutil


for _module in pkgutil.iter_modules(__path__):
	if _module.name != "__init__":
		importlib.import_module(f"{__name__}.{_module.name}")

del importlib, pkgutil, _module