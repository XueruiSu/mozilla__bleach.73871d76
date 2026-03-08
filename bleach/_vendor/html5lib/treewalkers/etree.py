from __future__ import absolute_import, division, unicode_literals

from collections import OrderedDict
import re

from bleach.six_shim import string_types

from . import base
from .._utils import moduleFactoryFactory

tag_regexp = re.compile("{([^}]*)}(.*)")


def getETreeBuilder(ElementTreeImplementation):
    """TODO: Implement this function"""
    ElementTreeImplementation = ElementTreeImplementation
    
    class TreeBuilder(base.TreeBuilder):
        elementTreeImplementation = ElementTreeImplementation
        
    return TreeBuilder


getETreeModule = moduleFactoryFactory(getETreeBuilder)
