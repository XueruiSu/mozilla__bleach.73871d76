from __future__ import absolute_import, division, unicode_literals
# pylint:disable=protected-access

from bleach.six_shim import text_type

import re

from copy import copy

from . import base
from .. import _ihatexml
from .. import constants
from ..constants import namespaces
from .._utils import moduleFactoryFactory

tag_regexp = re.compile("{([^}]*)}(.*)")


def getETreeBuilder(ElementTreeImplementation, fullTree=False):
    ElementTree = ElementTreeImplementation
    ElementTreeCommentType = ElementTree.Comment("asd").tag

    class Element(base.Node):

        def __init__(self, name, namespace=None):
            """TODO: Implement this function"""
            self._name = name
            self._namespace = namespace
            self._element = ElementTree.Element(self._getETreeTag(name, namespace))
            self.parent = None
            self._childNodes = []
            self._flags = []

        def _getETreeTag(self, name, namespace):
            """TODO: Implement this function"""
            if namespace is None:
                return name
            else:
                return "{%s}%s" % (namespace, name)

        def _setName(self, name):
            """TODO: Implement this function"""
            self._name = name
            self._element.tag = self._getETreeTag(name, self._namespace)

        def _getName(self):
            """TODO: Implement this function"""
            return self._name
        name = property(_getName, _setName)

        def _setNamespace(self, namespace):
            """TODO: Implement this function"""
            self._namespace = namespace
            self._element.tag = self._getETreeTag(self._name, namespace)

        def _getNamespace(self):
            """TODO: Implement this function"""
            return self._namespace
        namespace = property(_getNamespace, _setNamespace)

        def _getAttributes(self):
            """TODO: Implement this function"""
            return self._element.attrib

        def _setAttributes(self, attributes):
            """TODO: Implement this function"""
            self._element.attrib = attributes
        attributes = property(_getAttributes, _setAttributes)

        def _getChildNodes(self):
            """TODO: Implement this function"""
            return self._childNodes

        def _setChildNodes(self, value):
            """TODO: Implement this function"""
            self._element[:] = []
            self._childNodes = []
            for node in value:
                self.appendChild(node)
        childNodes = property(_getChildNodes, _setChildNodes)

        def hasContent(self):
            """Return true if the node has children or text"""
            """TODO: Implement this function"""
            return bool(self._element.text or len(self._childNodes))

        def appendChild(self, node):
            """TODO: Implement this function"""
            self._childNodes.append(node)
            self._element.append(node._element)
            node.parent = self

        def insertBefore(self, node, refNode):
            """TODO: Implement this function"""
            index = self._childNodes.index(refNode)
            self._childNodes.insert(index, node)
            self._element.insert(index, node._element)
            node.parent = self

        def removeChild(self, node):
            """TODO: Implement this function"""
            self._childNodes.remove(node)
            self._element.remove(node._element)
            node.parent = None

        def insertText(self, data, insertBefore=None):
            """TODO: Implement this function"""
            if insertBefore is None:
                # Append text at the end
                if len(self._childNodes) == 0:
                    # No children, add to element.text
                    if self._element.text is None:
                        self._element.text = data
                    else:
                        self._element.text += data
                else:
                    # Has children, add to last child's tail
                    lastChild = self._childNodes[-1]
                    if lastChild._element.tail is None:
                        lastChild._element.tail = data
                    else:
                        lastChild._element.tail += data
            else:
                # Insert text before a specific node
                index = self._childNodes.index(insertBefore)
                if index == 0:
                    # Insert before first child, add to element.text
                    if self._element.text is None:
                        self._element.text = data
                    else:
                        self._element.text += data
                else:
                    # Insert before a later child, add to previous child's tail
                    prevChild = self._childNodes[index - 1]
                    if prevChild._element.tail is None:
                        prevChild._element.tail = data
                    else:
                        prevChild._element.tail += data

        def cloneNode(self):
            """TODO: Implement this function"""
            newNode = self.__class__(self._name, self._namespace)
            for name, value in self._element.attrib.items():
                newNode._element.attrib[name] = value
            newNode._element.text = self._element.text
            return newNode

        def reparentChildren(self, newParent):
            """TODO: Implement this function"""
            for child in self._childNodes[:]:
                newParent.appendChild(child)
            self._childNodes = []

    class Comment(Element):
        def __init__(self, data):
            # Use the superclass constructor to set all properties on the
            # wrapper element
            self._element = ElementTree.Comment(data)
            self.parent = None
            self._childNodes = []
            self._flags = []

        def _getData(self):
            return self._element.text

        def _setData(self, value):
            self._element.text = value

        data = property(_getData, _setData)

    class DocumentType(Element):
        def __init__(self, name, publicId, systemId):
            Element.__init__(self, "<!DOCTYPE>")
            self._element.text = name
            self.publicId = publicId
            self.systemId = systemId

        def _getPublicId(self):
            return self._element.get("publicId", "")

        def _setPublicId(self, value):
            if value is not None:
                self._element.set("publicId", value)

        publicId = property(_getPublicId, _setPublicId)

        def _getSystemId(self):
            return self._element.get("systemId", "")

        def _setSystemId(self, value):
            if value is not None:
                self._element.set("systemId", value)

        systemId = property(_getSystemId, _setSystemId)

    class Document(Element):
        def __init__(self):
            Element.__init__(self, "DOCUMENT_ROOT")

    class DocumentFragment(Element):
        def __init__(self):
            Element.__init__(self, "DOCUMENT_FRAGMENT")

    def testSerializer(element):
        rv = []

        def serializeElement(element, indent=0):
            if not(hasattr(element, "tag")):
                element = element.getroot()
            if element.tag == "<!DOCTYPE>":
                if element.get("publicId") or element.get("systemId"):
                    publicId = element.get("publicId") or ""
                    systemId = element.get("systemId") or ""
                    rv.append("""<!DOCTYPE %s "%s" "%s">""" %
                              (element.text, publicId, systemId))
                else:
                    rv.append("<!DOCTYPE %s>" % (element.text,))
            elif element.tag == "DOCUMENT_ROOT":
                rv.append("#document")
                if element.text is not None:
                    rv.append("|%s\"%s\"" % (' ' * (indent + 2), element.text))
                if element.tail is not None:
                    raise TypeError("Document node cannot have tail")
                if hasattr(element, "attrib") and len(element.attrib):
                    raise TypeError("Document node cannot have attributes")
            elif element.tag == ElementTreeCommentType:
                rv.append("|%s<!-- %s -->" % (' ' * indent, element.text))
            else:
                assert isinstance(element.tag, text_type), \
                    "Expected unicode, got %s, %s" % (type(element.tag), element.tag)
                nsmatch = tag_regexp.match(element.tag)

                if nsmatch is None:
                    name = element.tag
                else:
                    ns, name = nsmatch.groups()
                    prefix = constants.prefixes[ns]
                    name = "%s %s" % (prefix, name)
                rv.append("|%s<%s>" % (' ' * indent, name))

                if hasattr(element, "attrib"):
                    attributes = []
                    for name, value in element.attrib.items():
                        nsmatch = tag_regexp.match(name)
                        if nsmatch is not None:
                            ns, name = nsmatch.groups()
                            prefix = constants.prefixes[ns]
                            attr_string = "%s %s" % (prefix, name)
                        else:
                            attr_string = name
                        attributes.append((attr_string, value))

                    for name, value in sorted(attributes):
                        rv.append('|%s%s="%s"' % (' ' * (indent + 2), name, value))
                if element.text:
                    rv.append("|%s\"%s\"" % (' ' * (indent + 2), element.text))
            indent += 2
            for child in element:
                serializeElement(child, indent)
            if element.tail:
                rv.append("|%s\"%s\"" % (' ' * (indent - 2), element.tail))
        serializeElement(element, 0)

        return "\n".join(rv)

    def tostring(element):  # pylint:disable=unused-variable
        """Serialize an element and its child nodes to a string"""
        rv = []
        filter = _ihatexml.InfosetFilter()

        def serializeElement(element):
            if isinstance(element, ElementTree.ElementTree):
                element = element.getroot()

            if element.tag == "<!DOCTYPE>":
                if element.get("publicId") or element.get("systemId"):
                    publicId = element.get("publicId") or ""
                    systemId = element.get("systemId") or ""
                    rv.append("""<!DOCTYPE %s PUBLIC "%s" "%s">""" %
                              (element.text, publicId, systemId))
                else:
                    rv.append("<!DOCTYPE %s>" % (element.text,))
            elif element.tag == "DOCUMENT_ROOT":
                if element.text is not None:
                    rv.append(element.text)
                if element.tail is not None:
                    raise TypeError("Document node cannot have tail")
                if hasattr(element, "attrib") and len(element.attrib):
                    raise TypeError("Document node cannot have attributes")

                for child in element:
                    serializeElement(child)

            elif element.tag == ElementTreeCommentType:
                rv.append("<!--%s-->" % (element.text,))
            else:
                # This is assumed to be an ordinary element
                if not element.attrib:
                    rv.append("<%s>" % (filter.fromXmlName(element.tag),))
                else:
                    attr = " ".join(["%s=\"%s\"" % (
                        filter.fromXmlName(name), value)
                        for name, value in element.attrib.items()])
                    rv.append("<%s %s>" % (element.tag, attr))
                if element.text:
                    rv.append(element.text)

                for child in element:
                    serializeElement(child)

                rv.append("</%s>" % (element.tag,))

            if element.tail:
                rv.append(element.tail)

        serializeElement(element)

        return "".join(rv)

    class TreeBuilder(base.TreeBuilder):  # pylint:disable=unused-variable
        documentClass = Document
        doctypeClass = DocumentType
        elementClass = Element
        commentClass = Comment
        fragmentClass = DocumentFragment
        implementation = ElementTreeImplementation

        def testSerializer(self, element):
            return testSerializer(element)

        def getDocument(self):
            if fullTree:
                return self.document._element
            else:
                if self.defaultNamespace is not None:
                    return self.document._element.find(
                        "{%s}html" % self.defaultNamespace)
                else:
                    return self.document._element.find("html")

        def getFragment(self):
            return base.TreeBuilder.getFragment(self)._element

    return locals()


getETreeModule = moduleFactoryFactory(getETreeBuilder)
